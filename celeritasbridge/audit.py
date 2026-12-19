"""Static, read-only compatibility report. Never imports game or mod code."""
from .classfile import ClassFile, Refused
from .jars import Jar
from .packscan import dependency_tables
from .profiles import identify, SODIUM, LEGACY, CEL, TAU

RENDERERS = ("sodium", "embeddium", "rubidium", "celeritas")
PREFIXES = (SODIUM, LEGACY, CEL, TAU)


def renderer_edges(metadata, loader):
    edges = []
    if loader == "fabric":
        for kind in ("depends", "recommends", "suggests", "breaks", "conflicts"):
            for mod, constraint in metadata.get(kind, {}).items():
                if mod in RENDERERS:
                    edges.append({"id":mod, "kind":kind, "range":constraint})
    else:
        for owner, deps in dependency_tables(metadata.get("dependencies", {})):
            for dep in deps:
                if dep["modId"] not in RENDERERS:
                    continue
                kind = dep.get("type", "required" if dep.get("mandatory") else "optional")
                edges.append({"id":dep["modId"], "owner":owner, "kind":kind,
                              "range":dep.get("versionRange", "*"), "side":dep.get("side", "BOTH")})
    return edges


def report(path, target, renderer=None):
    return inspect_jar(Jar(path,inventory_only=True),target,renderer)


def inspect_jar(jar, target, renderer=None):
    """Also accepts a bounded nested JAR, without extracting files to disk."""
    loader = target.split("-")[1]
    ids, metadata = jar.metadata(loader)
    edges = renderer_edges(metadata, loader)
    entry = {"file":jar.path.name, "sha256":jar.sha, "ids":ids, "dependencies":edges,
             "decision":"untouched", "notes":[], "renderer_mixins":[], "symbols":{}}
    try:
        profile = identify(jar, target)
        entry["decision"] = "candidate:" + profile.action
        entry["profile"] = profile.key
        entry["notes"].append(profile.rationale)
    except Refused as exc:
        entry["notes"].append(str(exc))
    if any(d["id"] in ("embeddium","celeritas") and d["kind"] in ("breaks", "incompatible","conflicts") and d.get("side")!="SERVER" for d in edges):
        entry["notes"].append("Declares an Embeddium or Celeritas incompatibility. Do not override the conflict.")
    if any(d["id"] == "sodium" and d["kind"] in ("depends", "required") and d.get("side")!="SERVER" for d in edges):
        entry["notes"].append("Hard Sodium dependency. A companion cannot repair discovery after loading.")
    seen = set()
    references,consumers={},set()
    for name in sorted(jar.names):
        if not name.endswith(".class"):
            continue
        raw = jar.read(name)
        if not any(s.encode() in raw or s.replace("/", ".").encode() in raw for s in PREFIXES):
            continue
        cls = ClassFile(raw)
        if b"Lorg/spongepowered/asm/mixin/Mixin;" in cls.pool:
            entry["renderer_mixins"].append(cls.name.replace("/", "."))
        for m in cls.references.values():
            if not m.owner.startswith(PREFIXES):
                continue
            consumers.add(cls.name)
            references.setdefault(m.owner,set()).add(m.name+m.descriptor)
            symbol = m.owner + "." + m.name + m.descriptor
            if symbol in seen:
                continue
            seen.add(symbol)
            if renderer is None:
                continue
            if m.owner + ".class" not in renderer.names:
                entry["symbols"][symbol] = "missing owner"
            else:
                owner = renderer.getclass(m.owner)
                decl = owner.fields if m.kind == 9 else owner.methods
                if (m.name,m.descriptor) not in decl:
                    entry["symbols"][symbol] = "not declared directly"
    entry["referenced_renderer_members"] = len(seen)
    entry["renderer_owners"]={k:sorted(references[k]) for k in sorted(references)}
    entry["referring_classes"]=sorted(consumers)
    if renderer is None:
        entry.pop("symbols")
    return entry


def audit(target, paths, renderer=None):
    data = {"target":target, "mode":"read-only", "runtime_verified":False, "addons":[]}
    if renderer:
        from .profiles import renderer_identity
        data["renderer"] = {"version":renderer_identity(renderer,target), "sha256":renderer.sha,
                            "provenance":"local, not certified"}
    blocked = False
    for path in paths:
        try:
            info = report(path,target,renderer)
        except (Refused, ValueError, KeyError) as e:
            info = {"file":path.name, "decision":"untouched", "notes":[str(e)]}
        blocked |= info["decision"] == "untouched"
        data["addons"].append(info)
    return data, blocked
