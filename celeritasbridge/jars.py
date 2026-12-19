"""Bounded input parsing and deterministic output. Never extract untrusted paths."""
from __future__ import annotations
from functools import cached_property
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from email.parser import BytesHeaderParser
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import re
import json
import tomllib
from .classfile import ClassFile, require, Refused

LIMIT = 96 * 1024**2
EXPANDED = 260 * 1024**2
VERSION = "0.6.0"
ID = "celeritasbridge"
ROOT = Path(__file__).resolve().parents[1]
TARGETS = json.loads((ROOT / "targets.json").read_text())
UPSTREAM = json.loads((ROOT / "upstream.json").read_text())


def digest(data):
    return sha256(data).hexdigest()


def valid_path(name):
    return bool(name and not name.startswith("/") and "\\" not in name and ":" not in name and
                not any(c in ("", ".", "..") for c in name.rstrip("/").split("/")) and
                not any(ord(c) < 32 for c in name))


class Jar:
    def __init__(self, path, *, inventory_only=False):
        self.path = Path(path)
        require(self.path.is_file() and self.path.stat().st_size <= LIMIT, f"Missing or oversized archive: {path}")
        self._load(self.path.read_bytes(), inventory_only)

    @classmethod
    def from_bytes(cls, name, data, *, inventory_only=False):
        jar = cls.__new__(cls)
        jar.path = Path(name)
        jar._load(data, inventory_only)
        return jar

    def _load(self, data, inventory_only=False):
        self.data = data
        require(len(self.data) <= LIMIT, f"Oversize archive: {self.path}")
        self.sha = digest(self.data)
        self.archive = ZipFile(BytesIO(self.data))
        entries = self.archive.infolist()
        # Large resource mods can have tens of thousands of textures but few classes.
        # Keep the original transformation limit and every compression/path guard.
        self.inventory_oversize = len(entries)>30000
        require(len(entries)<=(65536 if inventory_only else 30000), "Too many archive entries")
        require(sum(x.file_size for x in entries) <= EXPANDED, "Expanded archive too large")
        self.names = set()
        for entry in entries:
            name = entry.filename
            require(name not in self.names and valid_path(name), f"Invalid or duplicate JAR entry: {name!r}")
            require(not (entry.flag_bits & 1) and (entry.external_attr >> 28) != 10, "No encrypted entries or symlinks")
            self.names.add(name)
        self.classes = {}

    def read(self, name):
        require(name in self.names, f"{name} absent from {self.path.name}")
        return self.archive.read(name)

    def getclass(self, owner):
        if owner not in self.classes:
            cls = ClassFile(self.read(owner + ".class"))
            require(cls.name == owner, f"Unexpected owner for {owner}")
            self.classes[owner] = cls
        return self.classes[owner]

    @cached_property
    def manifest(self):
        if "META-INF/MANIFEST.MF" not in self.names:
            return {}
        data = self.read("META-INF/MANIFEST.MF").replace(b"\r\n ", b"").replace(b"\n ", b"")
        return BytesHeaderParser().parsebytes(data)

    def metadata(self, loader):
        if loader == "fabric":
            obj = json.loads(self.read("fabric.mod.json"))
            return {obj["id"]: (obj.get("name",obj["id"]), obj["version"])}, obj
        file = "META-INF/" + ("neoforge." if loader == "neoforge" else "") + "mods.toml"
        obj = tomllib.loads(self.read(file).decode("utf-8"))
        ids = {}
        for item in obj.get("mods", []):
            version = item["version"]
            if version == "${file.jarVersion}":
                version = self.manifest.get("Implementation-Version", "")
            require(item["modId"] not in ids, "Duplicate mod ID in metadata")
            ids[item["modId"]] = (item.get("displayName", ""), version)
        return ids, obj

    def unsigned(self):
        signed = any(re.match(r"^META-INF/(?:[^/]+\.(?:SF|RSA|DSA|EC)|SIG-[^/]*)$", n, re.I) for n in self.names)
        manifest = self.read("META-INF/MANIFEST.MF").lower() if "META-INF/MANIFEST.MF" in self.names else b""
        require(not signed and b"-digest:" not in manifest, "Refusing to transform a signed archive")

    def derive(self, output, edits):
        require(not self.inventory_oversize,"Oversize inventory-only archive cannot be transformed")
        self.unsigned()
        require(edits.keys() <= self.names, "Unexpected new entry")
        require(not Path(output).exists(), "Refusing to overwrite an existing file")
        with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=9) as dest:
            for entry in self.archive.infolist():
                name = entry.filename
                data = edits[name] if name in edits else self.read(name)
                info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.external_attr = entry.external_attr
                info.compress_type = ZIP_DEFLATED
                dest.writestr(info, data)
        check = Jar(output)
        require(check.names == self.names, "Entry set changed")
        for name in self.names:
            require(check.read(name) == (edits[name] if name in edits else self.read(name)), f"Output differs: {name}")
        return check
