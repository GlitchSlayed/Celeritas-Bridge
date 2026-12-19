#!/usr/bin/env python3
"""Reproducible checks on user's original stock binaries. Never publishes a mod."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from celeritasbridge.classfile import ClassFile, Refused, check_links, require
from celeritasbridge.jars import Jar, ROOT, digest
from celeritasbridge.profiles import (PROFILES, identify, prepare, renderer_identity, CEL, TAU, COO,
                             BRIDGE, API, SODIUM, LEGACY, MESH, Q)
from celeritasbridge.audit import audit

HISTORICAL = {
    "17b94c2001f16cac149c496f41c9033f78acfe6f1a9a61ebbc44495fa7bcb75e",
    "c6c6c1dd9e3c388a613f207505e0bccc483bac74fd76eca0420621f1a8664651",
}


def run(*args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)


def compile_java(out, renderer, coo, sspb):
    cp = os.pathsep.join(str(j.path) for j in (renderer, coo, sspb))
    src = [*(ROOT / "client/src/main/java").rglob("*.java"),
           *(ROOT / "adapters/coo/java").rglob("*.java"),
           *(ROOT / "adapters/sspb/java").rglob("ShadowOptions.java"),
           *(ROOT / "tests/java").rglob("*.java")]
    # No Minecraft, Mixin, Forge or NeoForge stand-ins. Deliberately only
    # compile independently linkable adapters with the supplied real JARs.
    run("java", "-m", "jdk.compiler/com.sun.tools.javac.Main", "-proc:none", "-classpath", cp, "-d", out, *src)
    run("java", "-Xverify:all", "-cp", out, "dev.glitchslayed.celeritasbridge.GuardTest")
    run("java", "-Xverify:all", "-cp", os.pathsep.join([str(out), str(renderer.path)]), "dev.glitchslayed.celeritasbridge.QuadTest")
    for path in sorted(out.rglob("*.class")):
        cls = ClassFile(path.read_bytes())
        check_links(cls, renderer.getclass, (CEL, TAU))
        check_links(cls, coo.getclass, (COO,))
        check_links(cls, sspb.getclass, ("rynnavinx/sspb/",))


def checks(folder: Path):
    print("READ-ONLY HISTORICAL REGRESSION. Not a loader launch or a release build.", flush=True)
    index = {}
    profiles = [p for p in PROFILES if p.key in {"coo","cable","sspb","veil-fix"}]
    wanted = set(HISTORICAL) | {p.sha for p in profiles}
    for path in sorted(folder.glob("*.jar")):
        if path.is_file() and path.stat().st_size <= 10_000_000:
            key = digest(path.read_bytes())
            if key in wanted:
                index[key] = Jar(path)
    missing = wanted - set(index)
    require(not missing, "Missing fixture SHA-256: " + ", ".join(sorted(missing)))
    stock = {p.key:index[p.sha] for p in profiles}
    for target in ("1.20.1-forge", "1.21.1-neoforge"):
        paths = [stock[p.key].path for p in profiles if p.target == target]
        summary, blocked = audit(target,paths)
        require(not blocked and len(summary["addons"]) == 2, "Stock identification")
    for profile in profiles:
        jar = stock[profile.key]
        try: identify(jar, "1.16.5-forge")
        except Refused: pass
        else: raise AssertionError("Accepted the wrong game version")
        with TemporaryDirectory() as tmp:
            changed = Path(tmp) / "changed.jar"
            changed.write_bytes(jar.data + b"repacked")
            try: identify(Jar(changed), profile.target)
            except Refused: pass
            else: raise AssertionError("Repacked input accepted")
    for signature in sorted(HISTORICAL):
        renderer = index[signature]
        try: renderer_identity(renderer, "1.20.1-forge")
        except Refused as ex:
            require("Wrong Celeritas base" in str(ex), "Unexpected archive refusal reason")
        else: raise AssertionError("Historical binary accepted in the current release path")
        print("Historical API reference", signature, flush=True)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "classes"
            out.mkdir()
            compile_java(out, renderer, stock["coo"], stock["sspb"])
            def resolve(owner):
                return ClassFile((out / (owner + ".class")).read_bytes())
            for p in profiles:
                jar = stock[p.key]
                # Exercise the pure mapping functions on an archived common ABI.
                # Do not issue a build lock or mislabel it as a 1.21.1 renderer.
                changes, report = prepare(p, jar, renderer)
                if p.key == "veil-fix":
                    require(not changes and len(report["omitted_anchors"]) == 2, "Unexpected fix scope")
                    print("  Veil Sodium Fix: two precise anchors checked; no derivative")
                    continue
                derived = jar.derive(root / (p.key + ".jar"), changes)
                second = jar.derive(root / (p.key + "-again.jar"), changes)
                require(derived.sha == second.sha, "Non-deterministic output")
                require(derived.archive.testzip() is None, "Archive failed CRC")
                require(derived.names == jar.names, "Entry list changed")
                symbols, classes = set(), []
                for name in sorted(derived.names):
                    if name not in changes:
                        require(derived.read(name) == jar.read(name), "Untouched entry changed")
                    if name.endswith(".class") and name in changes:
                        cls = derived.getclass(name[:-6])
                        original = jar.getclass(name[:-6])
                        require(cls.data[cls.tail:] == original.data[original.tail:], "Instruction body changed")
                        symbols |= check_links(cls, renderer.getclass, (CEL, TAU))
                        symbols |= check_links(cls, resolve, (BRIDGE,))
                        classes.append(name[:-6].replace("/", "."))
                if p.key == "coo":
                    path = "collections_of_optimizations.mixins.json"
                    require(derived.read(path) == jar.read(path), "A CoO mixin was dropped")
                    require(len(changes) == 14 and len(symbols) == 48, "CoO patch drift")
                    sink = derived.getclass(COO + "core/EntityMeshReuse$Sink")
                    require(API + "vertex/buffer/VertexBufferWriter" in sink.interfaces, "Writer not adapted")
                    sink.need_method("push","(Lorg/lwjgl/system/MemoryStack;JILorg/embeddedt/embeddium/api/vertex/format/VertexFormatDescription;)V")
                    for rel in MESH:
                        b = derived.read(COO + rel + ".class")
                        require(LEGACY.encode() not in b and SODIUM.encode() not in b, "Stray old ABI")
                    print("  CoO: 13 class symbol tables, 48 renderer/bridge symbols, unchanged mixin list")
                elif p.key == "cable":
                    require(len(changes) == 1 and len(symbols) == 7, "Cable patch drift")
                    print("  Cable Facades: one class symbol table, seven renderer symbols")
                elif p.key == "sspb":
                    cfg = json.loads(derived.read("sspb.mixins.json"))
                    require(cfg["client"] == ["minecraft.AmbientOcclusionFaceAccessor",
                            "minecraft.ModelBlockRendererAccessor","minecraft.frapi.ModelBlockRendererMixin"], "Accessor lost")
                    md = derived.metadata("neoforge")[1]
                    require({x["modId"] for x in md["dependencies"]["sspb"]} == {"neoforge","minecraft","celeritasbridge"}, "Bad SSPB dependency")
                    require(not any(k.startswith("sodium:") for k in md.get("modproperties",{}).get("sspb",{})), "Old options still wired")
                    print("  SSPB: settings-only; legacy Sodium lighting hook disabled; three common hooks retained")
                if classes:
                    subprocess.run(["java","-m","jdk.jdeps/com.sun.tools.javap.Main","-classpath",str(derived.path),"-p","-c",*classes],
                                   check=True, stdout=subprocess.DEVNULL)
                require(digest(jar.path.read_bytes()) == p.sha, "Original modified")
        require(digest(renderer.path.read_bytes()) == signature, "Renderer modified")
    print("Historical checks complete. Full NeoForge, Forge, Fabric and client launches remain separate.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder",type=Path,help="Directory containing the exact six stock test inputs in docs/TESTS.md")
    checks(ap.parse_args().folder.resolve())
