"""Read-only pack index and actual JAR inventory. No downloading or classloading."""
from __future__ import annotations
import json
import re
import tomllib
from pathlib import Path
from zipfile import ZipFile, BadZipFile
from .classfile import require, Refused
from .jars import Jar, LIMIT, digest, valid_path
from .profiles import CEL, TAU, SODIUM, LEGACY, find_profile

# These are research leads only. A name is NEVER a production transformation rule.
LEADS = {
    "cubes-without-borders":"fullscreen-settings", "cwb":"fullscreen-settings",
    "sodiumdynamiclights":"dynamic-lighting", "sodiumoptionsapi":"settings-api",
    "sodium-dynamic-lights":"dynamic-lighting", "sodium-options-api":"settings-api",
    "lambdynamiclights":"dynamic-lighting", "entity-model-features":"entity-model",
    "entitytexturefeatures":"entity-texture", "entity-texture-features":"entity-texture",
    "entity-culling":"entity-visibility-test", "entityculling":"entity-visibility-test",
    "better-block-entities":"block-entity-test", "polytone":"tint-and-lighting-test",
    "supplementaries":"block-entity-test", "ferritecore":"model-memory-test",
    "ferritecore-fabric":"model-memory-test", "fusion-connected-textures":"connected-texture-test",
    "fusion":"connected-texture-test", "codechicken-lib-1-8":"model-api-test",
    "codechickenlib":"model-api-test", "better-fps-render-distance":"view-distance-test",
    "mekalus":"shader-provider-id-check", "ctm":"connected-texture-test",
    "sodiumfpscapfix":"fps-limiter", "fwa":"animated-block-test",
    "mechanicals":"inspect-nested", "vanillin":"sprite-and-wheel-test", "bits-n-tracks":"shader-consumer",
    "terrain-slabs":"block-offset-test", "fastchunkgen":"settings-port",
    "collections-of-optimizations":"mesh-api", "sspb":"settings-only",
    "sodium": "renderer", "rubidium": "renderer", "embeddium": "renderer",
    "iris": "shader-provider", "irisshaders": "shader-provider", "oculus": "shader-provider",
    "flywheel": "wheel-provider", "create": "inspect-nested", "create-fabric": "inspect-nested",
    "colorwheel": "wheel-provider", "colorwheel-patcher": "shader-consumer",
    "iris-flw": "wheel-provider", "iris-flw-compat": "wheel-provider",
    "iris-flywheel-compat": "wheel-provider", "oculus-flywheel-compat": "wheel-provider",
    "reeses-sodium-options": "settings-port", "sodium-extra": "settings-and-render-port",
    "indium": "fabric-renderer-api", "continuity": "connected-texture-test",
    "moreculling": "occlusion-test", "cable-facades": "mesh-api",
    "immediatelyfast": "batching-test", "modernfix": "renderer-interaction-test",
    "copycats": "tint-and-occlusion-test", "veil": "renderer-conflict-check",
    "sodium-shadowy-path-blocks": "settings-only", "sodium-veil-fix": "fix-review",
}
CF_IDS = {
    328085: "create",
    448233: "entityculling",
    409087: "entity-culling",
    242818: "codechicken-lib-1-8",
    412082: "supplementaries",
    429235: "ferritecore",
    394468: "sodium",
    447673: "sodium-extra",
    455508: "irisshaders",
    459496: "indium",
    486392: "flywheel",
    511319: "reeses-sodium-options",
    556408: "sodium-shadowy-path-blocks",
    574856: "rubidium",
    581495: "oculus",
    630104: "moreculling",
    659897: "iris-flywheel-compat",
    686911: "immediatelyfast",
    790626: "modernfix",
    908741: "embeddium",
    968398: "copycats",
    1140577: "cable-facades",
    1254143: "colorwheel",
    1285475: "colorwheel-patcher",
}
TRACK = {"sodium","embeddium","rubidium","celeritas","iris","oculus","flywheel",
         "colorwheel","colorwheel_patcher","irisflw","create","indium"}
OWNERS = {"sodium":SODIUM, "legacy-sodium":LEGACY, "embeddium":CEL, "celeritas":TAU,
          "iris":"net/irisshaders/iris/", "flywheel":"dev/engine_room/flywheel/",
          "colorwheel":"dev/djefrey/colorwheel/"}
LOADERS = {"forge":"META-INF/mods.toml", "neoforge":"META-INF/neoforge.mods.toml",
           "fabric":"fabric.mod.json"}
MAX_INDEX = 8 * 1024**2


def slug(filename):
    stem = Path(filename).name.lower().replace("_","-")
    for name in sorted(LEADS, key=len, reverse=True):
        if stem == name + ".pw.toml" or re.fullmatch(
                re.escape(name) + r"-(?:(?:fabric|forge|neoforge|mc)-?)?(?:mc)?\d.*\.jar", stem):
            return name
    return ""


def _unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Ambiguous duplicate JSON key")
    return obj


def _index(path):
    require(path.is_file(), "Expected a saved pack index or a mods directory")
    if path.suffix.lower() in {".mrpack",".zip"}:
        with ZipFile(path) as z:
            options = [e for e in z.infolist() if e.filename in {"modrinth.index.json","manifest.json"}]
            require(len(options)==1 and options[0].file_size <= MAX_INDEX, "Missing/ambiguous or oversized pack index")
            return ".json", z.read(options[0]).decode("utf-8-sig")
    require(path.stat().st_size <= MAX_INDEX, "Oversized pack index")
    return path.suffix.lower(), path.read_text(encoding="utf-8-sig")


def inventory(target, path):
    """Return normalized identities. CurseForge IDs can include resources, not just mods."""
    typ, text = _index(path)
    mc, loader = target.split("-")
    records = []
    def add(identity, key, **extra):
        row = {"identity":identity, **extra}
        if key in LEADS:
            row.update(project=key, lead=LEADS[key])
        records.append(row)
    if typ == ".md":
        kind = "curseforge-modlist"
        for f, k, i in re.findall(r"\[([^\n]{1,500}?\.jar)\]\(https://(?:www\.)?curseforge\.com/minecraft/mc-mods/([^/ )]+)/files/(\d+)\)",text,re.I):
            add("cf:"+k+":"+i, k, filename=f)
        require(len(records)==len(re.findall(r"\.jar\]\(", text,re.I)), "Unresolved file links in mod list")
    elif typ == ".toml":
        kind = "packwiz"
        obj = tomllib.loads(text)
        for row in obj["files"]:
            f = row["file"]
            if f.startswith("mods/") and f.endswith((".jar",".pw.toml")):
                require(valid_path(f), "Unsafe pack path")
                h = row["hash"]
                require(re.fullmatch(r"[0-9a-fA-F]{8,128}",h), "Invalid Packwiz digest")
                add(f+":"+h,slug(f),filename=f)
    elif typ == ".json":
        obj = json.loads(text, object_pairs_hook=_unique)
        require(isinstance(obj,dict), "Expected JSON object")
        if obj.get("manifestType") == "minecraftModpack":
            kind = "curseforge-manifest"
            game = obj["minecraft"]
            require(game["version"] == mc and any(ld["id"].startswith(loader+"-")
                    and ld.get("primary",True) for ld in game["modLoaders"]), "Wrong game/loader in pack")
            for row in obj["files"]:
                p,f = row["projectID"], row["fileID"]
                require(type(p) is type(f) is int and min(p,f)>0, "Bad CurseForge file identity")
                add(f"cf:{p}:{f}", CF_IDS.get(p), required=row.get("required",True))
        elif any(k.endswith(" (modloader)") for k in obj):
            kind = "crash-assistant"
            markers = [v for k,v in obj.items() if k.endswith(" (modloader)")]
            require(len(markers)==1 and isinstance(markers[0],dict) and
                    markers[0].get("modId")==loader, "Wrong or ambiguous Crash Assistant loader")
            ld = markers[0].get("version","")
            # These records identify Forge 47 and NeoForge 21.1; no guess from pack name.
            require(isinstance(ld,str) and (
                    (target=="1.20.1-forge" and re.fullmatch(r"fmlloader-1\.20\.1-47\.\d+\.\d+\.jar",ld))
                    or (target=="1.21.1-neoforge" and re.fullmatch(r"neoforge-21\.1\.\d+",ld))),
                    "Unsupported game/loader in Crash Assistant inventory")
            for f,row in obj.items():
                require(isinstance(row,dict) and row.get("jarName")==f and valid_path(f) and "/" not in f,
                        "Unsafe or mismatched Crash Assistant filename")
                if f.endswith((" (resourcepack)"," (datapack)"," (modloader)")):
                    continue
                require(f.endswith(".jar"), "Unrecognized Crash Assistant record")
                h = row.get("modrinthHash","")
                i, v = row.get("modId",""),row.get("version","")
                require(all(isinstance(x,str) and len(x)<512 and not any(ord(c)<32 for c in x)
                            for x in (i,v,h)) and (not h or re.fullmatch("[0-9a-f]{40}",h)),
                        "Invalid Crash Assistant artifact metadata")
                key = slug(f) or i.lower().replace("_","-")
                fields = {"filename":f}
                if h: fields["sha1"]=h
                if i: fields["reported_id"]=i
                if v: fields["version"]=v
                add("ca:"+json.dumps([f,i,v,h],ensure_ascii=True,separators=(",",":")),key,**fields)
        else:
            kind = "modrinth"
            dep = obj["dependencies"]
            require(obj.get("game")=="minecraft" and dep["minecraft"] == mc and
                    ("fabric-loader" if loader=="fabric" else loader) in dep, "Wrong game/loader in pack")
            for row in obj["files"]:
                f = row["path"]
                if f.startswith("mods/") and f.endswith(".jar"):
                    require(valid_path(f), "Unsafe pack path")
                    h = row["hashes"]["sha1"]
                    require(re.fullmatch("[0-9a-f]{40}",h), "Invalid Modrinth file hash")
                    add(f+":"+h,slug(f),filename=f,client=row.get("env",{}).get("client","required"))
    else:
        raise Refused("Use MODLIST.md, Packwiz index.toml, a CurseForge manifest, .mrpack or a mods directory")
    require(0 < len(records) <= 10000, "Empty or excessive pack index")
    keys = [r["identity"] for r in records]
    if kind in ("packwiz","modrinth"):
        require(len({r["filename"] for r in records})==len(records),"Duplicate mod path")
    require(len(set(keys))==len(keys), "Duplicate pack IDs/paths")
    hash_id = digest(("\n".join(sorted(keys))+"\n").encode())
    return {"mode":"manifest-only", "target":target, "format":kind, "records":len(records),
            "normalized_sha256":hash_id, "runtime_verified":False,
            "leads":[r for r in records if "lead" in r], "unmapped":sum("lead" not in r for r in records),
            "scope":"IDs and names only. Not installed state, loader verification, or authorization to patch."}


def dependency_tables(node,path=()):
    # TOML treats a dotted unquoted owner (e.g. Model Fix's version) as nested tables.
    require(len(path)<=8 and isinstance(node,dict), "Malformed dependency table")
    for k,v in node.items():
        owner=(*path,k)
        if isinstance(v,dict):
            yield from dependency_tables(v,owner)
        else:
            require(isinstance(v,list) and all(isinstance(d,dict) for d in v), "Bad dependency rows")
            yield ".".join(owner),v


def required_ids(meta,loader):
    """Abstract client-side required edges. Never infer a dependency just from a class name."""
    if loader=="fabric":
        return sorted(meta.get("depends",{}))
    return sorted({dep["modId"] for owner,entries in dependency_tables(meta.get("dependencies",{}))
                   for dep in entries if dep.get("side","BOTH").upper()!="SERVER" and
                   dep.get("type","required" if dep.get("mandatory") else "optional").lower()=="required"})


def conflict_paths(rows):
    """A bounded, reverse dependency walk. Nested artifacts are candidates, not certainty
    about which version the launcher selects. Keep filenames to distinguish duplicate IDs.
    """
    from collections import defaultdict,deque
    parents=defaultdict(set)
    roots=[]
    by_file={r["source"]:r for r in rows}
    by_id=defaultdict(set)
    for r in rows:
        for mod in r["ids"]:by_id[mod].add(r["source"])
    for r in rows:
        src=r["source"]
        if "!" in src:
            ancestor=src.rsplit("!",1)[0]
            if ancestor in by_file:parents[src].add((ancestor,"bundles"))
        for dep in r.get("requires",[]):
            for child in by_id.get(dep,()):
                if child!=src:parents[child].add((src,"requires"))
        names={e["id"] for e in r["edges"] if e["id"] in {"embeddium","celeritas"}
               and e["kind"] in {"incompatible","breaks","conflicts"}}
        if names:roots.append((src,sorted(names)))
    found=[]
    for root,names in sorted(roots):
        queue = deque([(root,[root],[])])
        seen={root}
        while queue:
            item,path,edges=queue.popleft()
            # One shortest path per source/conflict. Do not emit unbounded dependency trees.
            if edges:
                found.append({"files":path,"links":edges,"blocked_renderer_ids":names,
                              "ids":[sorted(by_file[s]["ids"]) for s in path]})
                if len(found)>=512:return found
            if len(edges)==6:continue
            for parent,relation in sorted(parents[item]):
                if parent in seen:continue
                seen.add(parent)
                queue.append((parent,[parent]+path,[relation]+edges))
    return found


def metadata_edges(meta, loader):
    if loader == "fabric":
        for kind in ("depends","suggests","recommends","conflicts","breaks"):
            for name, constraint in meta.get(kind,{}).items():
                if name in TRACK:
                    yield {"id":name,"kind":kind,"range":constraint}
    else:
        for owner, deps in dependency_tables(meta.get("dependencies",{})):
            for d in deps:
                if d["modId"] in TRACK and d.get("side","BOTH").upper() != "SERVER":
                    yield {"id":d["modId"],"owner":owner,
                           "kind":d.get("type","required" if d.get("mandatory") else "optional").lower(),
                           "range":d.get("versionRange","*")}


def nested(jar, loader):
    descriptors = []
    if "META-INF/jarjar/metadata.json" in jar.names:
        for e in json.loads(jar.read("META-INF/jarjar/metadata.json"))["jars"]:
            descriptors.append((e["path"], e.get("version",{}).get("artifactVersion")))
    if loader == "fabric" and "fabric.mod.json" in jar.names:
        for e in json.loads(jar.read("fabric.mod.json")).get("jars",[]):
            descriptors.append((e["file"],None))
    seen = {}
    for f,v in descriptors:
        require(valid_path(f) and f.endswith(".jar") and "!" not in f, "Invalid nested archive path")
        if f in seen:
            require(seen[f] == v, "Conflicting nested versions at "+f)
            continue  # identical JarJar archive can have multiple Maven group aliases
        seen[f] = v
        yield f,v


def _scan(jar, target, trace, record, budget, depth=0, declared=None):
    loader = target.split("-")[1]
    require(depth <= 4 and budget[0] > 0, "Nested JAR depth/count limit")
    budget[0] -= 1
    budget[1] -= sum(i.file_size for i in jar.archive.infolist())
    require(budget[1] >= 0, "Cumulative expanded JAR limit exceeded")
    ids,meta = ({},{})
    foreign={}
    if LOADERS[loader] in jar.names:
        ids,meta = jar.metadata(loader)
    elif any(path in jar.names for path in LOADERS.values()):
        require(depth>0,"Different loader metadata at "+trace)
        # Inspect declared dependencies, but do not report a Fabric descriptor in a
        # nested NeoForge helper as an installed Fabric provider.
        for other,path in LOADERS.items():
            if path in jar.names:
                modids,other_meta = jar.metadata(other)
                foreign[other]={"ids":{k:v[1] for k,v in modids.items()},
                                "edges":list(metadata_edges(other_meta,other))}
    edges = list(metadata_edges(meta, loader))
    found = set()
    mixins = []
    for name in sorted(jar.names):
        if not name.endswith(".class"): continue
        data = jar.read(name)
        hits = [key for key, prefix in OWNERS.items() if not name.startswith(prefix)
                and (prefix.encode() in data or prefix.replace("/",".").encode() in data)]
        if hits:
            found.update(hits)
            if b"Lorg/spongepowered/asm/mixin/Mixin;" in data:
                mixins.append(name[:-6].replace("/","."))
    profile = find_profile(jar, target)
    entry = {"source":trace,"sha256":jar.sha,"ids":{key:v[1] for key,v in ids.items()},
             "edges":edges,"requires":required_ids(meta,loader),"class_references":sorted(found),"possible_mixins":mixins,
             "declared_version":declared, "profile":profile.key if profile else None}
    if foreign: entry["foreign_metadata"]=foreign
    record(entry,jar)
    for path,ver in nested(jar,loader):
        require(jar.archive.getinfo(path).file_size <= LIMIT, "Nested JAR too large")
        child = Jar.from_bytes(path,jar.read(path),inventory_only=True)
        _scan(child,target,trace+"!"+path,record,budget,depth+1,ver)


def scan_folder(target, folder, record=None):
    require(folder.is_dir() and not folder.is_symlink(), "Select a real client mods directory")
    paths = sorted(x for x in folder.iterdir() if x.suffix.lower()==".jar")
    require(0 < len(paths) <= 2500, "Empty or oversized mod list")
    rows, errors = [], []
    def capture(row, jar):
        rows.append(row)
        if record is not None:
            record(row,jar)
    for path in paths:
        try:
            require(path.is_file() and not path.is_symlink() and "!" not in path.name, "Not a regular unambiguous local JAR")
            _scan(Jar(path,inventory_only=True),target,path.name,capture,[128,512*1024**2])
        except (OSError,BadZipFile,KeyError,ValueError,TypeError,RuntimeError,IndexError,AttributeError) as exc:
            errors.append({"file":path.name,"reason":str(exc)})
    return _result(target,len(paths),rows,errors)


def _result(target,top_count,rows,errors):
    return {"mode":"static-jars","target":target,"runtime_verified":False,
            "top_level":top_count,"scanned":len(rows),"jars":rows,"errors":errors,
            "scope":"Top-level JAR records and declared nested dependencies only. References can be dormant; "
                    "foreign metadata on nested libraries is not loader registration."}


def scan_archive(target, path):
    """Local instance ZIP, never expanded onto disk. Ignore disabled/nested backup directories."""
    require(path.is_file() and not path.is_symlink() and path.suffix.lower()==".zip",
            "Expected a local instance ZIP")
    require(path.stat().st_size<=4*1024**3, "Instance ZIP too large")
    with ZipFile(path) as z:
        require(len(z.infolist())<=100000,"Too many instance ZIP entries")
        jars=[e for e in z.infolist() if e.filename.lower().endswith(".jar")]
        root=[e for e in jars if "/" not in e.filename]
        mods=[e for e in jars if e.filename.startswith("mods/") and e.filename.count("/")==1]
        require(bool(root)!=bool(mods),"Select a ZIP with JARs either at root or directly inside mods/")
        selected=root or mods
        require(0<len(selected)<=2500 and sum(e.file_size for e in selected)<=4*1024**3,
                "Instance JAR count/size exceeded")
        require(len({e.filename.casefold() for e in selected})==len(selected), "Duplicate archive paths")
        rows,errors=[],[]
        for info in sorted(selected,key=lambda e:e.filename):
            name=info.filename
            try:
                require(valid_path(name) and "!" not in name and not info.flag_bits&1 and
                        info.external_attr>>28!=10 and info.file_size<=LIMIT, "Unsafe or oversized member")
                jar=Jar.from_bytes(name,z.read(info),inventory_only=True)
                _scan(jar,target,Path(name).name,lambda row,_:rows.append(row),[128,512*1024**2])
            except (OSError,BadZipFile,KeyError,ValueError,TypeError,RuntimeError,IndexError,AttributeError) as exc:
                errors.append({"file":name,"reason":str(exc)})
    result = _result(target,len(selected),rows,errors)
    result["mode"]="static-instance-zip"
    result["ignored_nested_or_backup_jars"]=len(jars)-len(selected)
    return result


def brief(report):
    """Triage only. A hard dependency may need a bridge, not automatic removal."""
    data={key:v for key,v in report.items() if key!="jars"}
    need,conflict,profiles,foreign,nested=[],[],[],[],[]
    for row in report["jars"]:
        name=row["source"]
        if row.get("foreign_metadata"):
            foreign.append({"file":name,"metadata":row["foreign_metadata"]})
        if row["profile"]:profiles.append({"file":name,"profile":row["profile"]})
        if "!" in name and "flywheel" in row["ids"]:
            nested.append({"file":name,"version":row["ids"]["flywheel"],"sha256":row["sha256"]})
        for e in row["edges"]:
            if e["kind"] in {"depends","required"} and e["id"] in {"sodium","rubidium","oculus","colorwheel"}:
                need.append({"file":name,"dependency":e})
            if e["kind"] in {"incompatible","breaks","conflicts"} and e["id"] in {"embeddium","celeritas"}:
                conflict.append({"file":name,"dependency":e})
    data.update(conflict_paths=conflict_paths(report["jars"]),exact_candidates=profiles,required_other_providers=need,declared_renderer_conflicts=conflict,
                nested_flywheel=nested,nested_foreign_metadata=foreign)
    return data
