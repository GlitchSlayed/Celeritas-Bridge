"""Opt-in native Flywheel/Colorwheel handoff. No loader aliases or blanket mixin skips."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from .classfile import Member, require, check_links, Refused
from .jars import Jar, digest, ID
from .packscan import scan_folder
from .profiles import CEL, TAU, IMPL, API, NEW

TARGET = "1.21.1-neoforge"
CREATE = "ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a"
FLYWHEEL = "31dda15c205eb596d3b3449ef03f6af7363a6cd35b3da4bfe916b304f9e5337e"
COLORWHEEL = "41674df89ec29fed6ec5518a8a9029c88a2ecd6cfbd82193772146dd7cd6259a"
NEST = "META-INF/jarjar/flywheel-neoforge-1.21.1-1.0.6.jar"
MECHANICALS = "0ce9bb97a68a2fc7340695eacd5b9898f2dc481dc6384df62bfb10c92c9de549"
VANILLIN = "1ea25a39b1a25f66a88b73789811371b216aa5668117b62811969db9f4cb53df"
FLYWHEEL_107 = "05d170be7d3b46b5bcfe2672e9530ac50ac2dedb44999065bde3c4999079dba3"
NEST_107 = "META-INF/jars/flywheel-neoforge-1.21.1-1.0.7-49.jar"
COORD = {"group":"dev.engine-room.flywheel","artifact":"flywheel-neoforge-1.21.1"}
# No generic version resolver: only these exact host/nested tuples and ranges.
HOSTS = {
    CREATE: ("create","6.0.10",NEST,FLYWHEEL,"[1.0.6,2.0)"),
    MECHANICALS: ("mechanicals","1.1.6",NEST,FLYWHEEL,"[1.0.6,2.0)"),
    VANILLIN: ("vanillin","1.1.4-49",NEST_107,FLYWHEEL_107,"[1.0.7-49,)"),
}
VERSIONS = {FLYWHEEL:"1.0.6", FLYWHEEL_107:"1.0.7-49"}
VAN = "dev/engine_room/vanillin/"
ANIM = VAN+"item/SodiumAnimatedTextureCompat"
VAN_SPRITE = "net/caffeinemc/mods/sodium/client/render/texture/SpriteUtil"
SPRITE = API+"render/texture/SpriteUtil"
FLW = "dev/engine_room/flywheel/"
FC = FLW+"impl/compat/EmbeddiumCompat"
HOOK = FC+"$Internals"
IRIS = "net/irisshaders/iris/"
NATIVE = IRIS+"compat/flywheel/"
BACKEND = NATIVE+"ClrwlBackend"
FBE = FLW+"api/backend/Backend"
MANAGER = FBE+"Manager"
EVENT = API+"ChunkDataBuiltEvent"
LEGACY_PATCH = IMPL+"asm/legacy/LegacyAddonPatcher"
FLAG = ID+".native-wheels"
# Exact nested libraries carrying foreign descriptors. Never treat actual unreviewed
# foreign providers as harmless simply because they arrived through JarJar.
HELPERS = {
    "0f0ec5f9a0cdbff937fb36542eb568988f27e6eb7f848cb4df35ad202ced53a7":("fabric","sable_rapier"),
    "6ca55d34cf2b3ba5330a308caf8cb86ecf3c8d92f60bd66c3532a5b14f99c6e4":("forge","mixinsquared"),
}
COMPETING = {"colorwheel", "irisflw", "colorwheel_patcher"}
PROVIDERS = {"sodium","embeddium","rubidium","celeritas","oculus","iris"}
MIXIN = "mixins.oculus.compat.flywheel.json"
BITS_INPUTS = {"create","sable","bits_n_bobs","aeronautics_bundled"}


@dataclass
class Wheels:
    outer: Jar
    flywheel: Jar
    colorwheel: Jar | None
    scanned: int

    companions: tuple = ()
    inspected_inputs: tuple = ()

    @property
    def nested(self):
        return self.outer.sha in HOSTS

    @property
    def pairs(self):
        return ((self.outer,self.flywheel),) + self.companions

    @property
    def hosts(self):
        return {HOSTS[o.sha][0]:(HOSTS[o.sha][1],o) for o,fw in self.pairs if o.sha in HOSTS}

    def summary(self):
        return {"inspected_inputs":list(self.inspected_inputs),"flywheel":VERSIONS[self.flywheel.sha],
                "source":(" + ".join(self.hosts)+" JarJar") if self.nested else "standalone",
                "hosts":{key:{"version":v,"sha256":j.sha} for key,(v,j) in self.hosts.items()},
                "selection":"only reviewed provider satisfying all nested ranges" if self.nested else "standalone",
                "flywheel_sha256":self.flywheel.sha,"container_sha256":self.outer.sha,
                "external_colorwheel":self.colorwheel.sha if self.colorwheel else None,
                "scanned":self.scanned,"runtime_verified":False}


def validate_pair(parent,fw):
    if parent.sha==FLYWHEEL:
        require(fw.sha==FLYWHEEL, "Unrecognized standalone Flywheel")
        return
    require(parent.sha in HOSTS,"Unreviewed container")
    name,v,path,want,rng = HOSTS[parent.sha]
    require(fw.sha==want and parent.read(path)==fw.data, "Unreviewed nested Flywheel")
    registry = json.loads(parent.read("META-INF/jarjar/metadata.json"))["jars"]
    rows = [x for x in registry if x.get("identifier")==COORD or x["path"]==path]
    require(len(rows)==1 and rows[0]["identifier"]==COORD and rows[0]["path"]==path and
            rows[0]["version"]=={"artifactVersion":VERSIONS[want],"range":rng} and
            not rows[0].get("isObfuscated",False), "Changed JarJar resolution for "+name)
    ids,_ = parent.metadata("neoforge")
    require(set(ids)=={name} and ids[name][1]==v, "Wrong Flywheel host version")


def vanillin_edits(stock,renderer,loader):
    """Keep the stock animated-item tracking and reload lifecycle; change only the gate and API owner."""
    require(stock.sha==VANILLIN, "Unknown Vanillin input")
    ids,_ = renderer.metadata(loader)
    require(ids["embeddium"][0]=="Celeritas" and "sodium" not in ids,
            "Vanillin needs the actual Celeritas provider")
    require(VAN_SPRITE+".class" not in renderer.names, "Upstream now provides Sodium SpriteUtil; re-review")
    stock.unsigned()
    gate = stock.getclass(ANIM)
    gate.need_call("<clinit>","()V",Member(VAN+"VanillinXplat","isModLoaded","(Ljava/lang/String;)Z",11))
    gate.need_method("onReloadRenderer","()V")
    changed, n = gate.remap({"sodium":"embeddium"})
    require(n==1 and b"embeddium" in changed.pool and b"sodium" not in changed.pool,
            "Vanillin provider gate drift")
    inner = stock.getclass(ANIM+"$Internals")
    linked,n = inner.remap({VAN_SPRITE:SPRITE})
    refs = check_links(linked,renderer.getclass,(CEL,TAU))
    require(n==1 and len(refs)==2 and {x.name for x in refs}=={"hasAnimation","markSpriteActive"},
            "Vanillin sprite contract drift")
    return {ANIM+".class":changed.data,ANIM+"$Internals.class":linked.data}


def preflight(target, folder, planned=()):
    """Discover actual mod IDs and dependencies (including JarJar), never trust a filename."""
    selected = {}
    def remember(row,jar):
        if jar.sha in HOSTS or jar.sha in VERSIONS or jar.sha==COLORWHEEL:
            selected[row["source"]] = jar
    report = scan_folder(target, folder, remember)
    rows = report["jars"]
    providers = [row for row in rows if "flywheel" in row["ids"]]
    color = [row for row in rows if "colorwheel" in row["ids"]]
    issues = [e["file"]+": "+e["reason"] for e in report["errors"]]
    if target != TARGET:
        issues.append("Read-only node: no reviewed native wheel staging profile for "+target)
    if any(str(row["ids"]["flywheel"]).startswith("0.") for row in providers):
        issues.append("Flywheel 0.x predates this native backend. Do not replace it with a cross-version 1.x JAR.")
    if target=="1.20.1-forge" and any(str(row["ids"]["flywheel"]).startswith("1.0.2") for row in providers):
        issues.append("Create bundles an older Flywheel. Review a same-loader 1.0.6+ provider and actual JarJar selection.")
    if not providers:
        issues.append("No Flywheel provider found")
    pairs = []
    for row in providers:
        source = row["source"]
        v = VERSIONS.get(row["sha256"])
        if not v or row["ids"] != {"flywheel":v}:
            issues.append(source+": Flywheel "+str(row["ids"]["flywheel"])+" is not a reviewed binary")
            continue
        parent,sep,child = source.partition("!")
        outer = selected.get(parent)
        if not outer or (sep and (outer.sha not in HOSTS or child!=HOSTS[outer.sha][2] or
                                  row["declared_version"]!=v)) or (not sep and outer.sha!=FLYWHEEL):
            issues.append("Unknown Flywheel container or JarJar declaration: "+source)
            continue
        try:
            validate_pair(outer,selected[source])
        except Refused as exc:
            issues.append(str(exc))
            continue
        pairs.append((outer,selected[source]))
    owners = {o.sha for o,_ in pairs}
    if len(owners)!=len(pairs) or (FLYWHEEL in owners and len(pairs)!=1):
        issues.append("Duplicate host or standalone + nested Flywheel. Do not guess loader selection.")
    # Identical 1.0.6 in Create/Mechanicals. Vanillin requires >=1.0.7-49;
    # its release is the only provided choice also below 2.0 for these exact inputs.
    pairs.sort(key=lambda pair: (VANILLIN,CREATE,MECHANICALS,FLYWHEEL).index(pair[0].sha))
    if len(color)>1:
        issues.append("Multiple standalone Colorwheel providers")
    for row in color:
        if (row["sha256"]!=COLORWHEEL or "!" in row["source"] or
                row["ids"]!={"colorwheel":"1.3.3+mc1.21.1"}):
            issues.append("Unreviewed Colorwheel, never auto-omit: "+row["source"])
    for sha,(owner,*_) in HOSTS.items():
        if any(owner in row["ids"] and (row["sha256"]!=sha or "!" in row["source"]) for row in rows):
            issues.append(owner+" version not reviewed for this handoff")
    reviewed = {jar.sha for _,jar in planned}
    for row in rows:
        source, ids = row["source"], set(row["ids"])
        if row.get("foreign_metadata"):
            helper = HELPERS.get(row["sha256"])
            if not helper or helper[1] not in row["foreign_metadata"].get(helper[0],{}).get("ids",{}):
                issues.append(source+": unknown nested foreign metadata; review before staging")
        if not ids and "!" not in source:
            issues.append("No recognized top-level loader metadata: "+source)
        if "!" not in source and row["sha256"] in reviewed:
            # Only exact staged profiles may replace a dependency before discovery.
            if row["profile"]=="veil-fix": continue
            if row["profile"]=="bits" and CREATE in owners:
                # Exact hash, only one Colorwheel reference; prepare() checks its merge method
                # and installs an equivalent native target before any profile is emitted.
                continue
        if ids & (PROVIDERS | {"irisflw","colorwheel_patcher",ID}):
            issues.append(source+": conflicting provider, patcher or previous bridge; remove from the disposable input")
        if "colorwheel" in ids:
            continue
        if "colorwheel" in row["class_references"] or any(e["id"] in COMPETING and
                e["kind"] not in {"incompatible","breaks","conflicts"} for e in row["edges"]):
            issues.append(source+": standalone Colorwheel/compat consumer; needs its own adapter")
        for dep in row["edges"]:
            kind, name = dep["kind"], dep["id"]
            if name in {"embeddium","celeritas"} and kind in {"incompatible","breaks","conflicts"}:
                issues.append(source+": declares a renderer conflict")
            if name in {"sodium","rubidium","oculus"} and kind in {"required","depends"}:
                if name=="sodium" and row["profile"]=="sspb" and row["sha256"] in reviewed: continue
                issues.append(source+": requires "+name)
    issues=list(dict.fromkeys(issues))
    out = {"mode":"wheel-preflight","target":target,"runtime_verified":False,
           "source_count":report["top_level"],"scanned":report["scanned"],
           "providers":providers,"external_colorwheel":color,"blockers":issues,
           "scope":"Static checks only. No game, backend, shader pack, or complete modpack certification."}
    if issues:
        return out, None
    result = Wheels(*pairs[0], selected[color[0]["source"]] if color else None,
                    report["scanned"], tuple(pairs[1:]),
                    tuple(sorted({k for row in rows for k in row["ids"] if k in BITS_INPUTS})))
    out["candidate"] = result.summary()
    return out, result


def require_inputs(target, folder, planned=()):
    report, wheels = preflight(target,folder,planned)
    require(wheels is not None, "Wheel preflight: "+"; ".join(report["blockers"][:8]))
    return wheels


def _native(renderer, flywheel, loader):
    """Reject a stub Iris identity. Check shader assets, initialization, mixins and real Flywheel API."""
    ids,meta = renderer.metadata(loader)
    require("iris" in ids and "colorwheel" not in ids, "Expected Celeritas Shaders, not external Colorwheel")
    deps = meta["dependencies"]["embeddium"]
    require(any(d["modId"]=="flywheel" and d.get("versionRange")=="[1.0.6,)" for d in deps),
            "Unreviewed renderer Flywheel range")
    require(any(d["modId"]=="colorwheel" and (d.get("versionRange")=="(,0)" or
            d.get("type")=="incompatible") for d in deps), "Unreviewed Colorwheel exclusion")
    registrations = {n.strip() for n in renderer.manifest.get("MixinConfigs","").split(",")}
    registrations.update(e["config"] for e in meta.get("mixins",[]))
    require(MIXIN in registrations, "Native Flywheel mixins not registered")
    cfg = json.loads(renderer.read(MIXIN))
    prefix = NATIVE.replace("/",".")+"mixin"
    require(cfg.get("required") and cfg["package"]==prefix and
            cfg["plugin"]==prefix+".OculusFlywheelCompatMixinPlugin", "Native mixin gate changed")
    guard = renderer.getclass(cfg["plugin"].replace(".","/"))
    require(b"flywheel" in guard.pool and b"isModLoaded" in guard.pool, "Missing native Flywheel gate")
    required = {"BlockEntityStorageMixin":"impl/visualization/storage/BlockEntityStorage",
                "EntityStorageMixin":"impl/visualization/storage/EntityStorage",
                "MeshEmitterManagerMixin":"lib/model/baked/MeshEmitterManager",
                "MeshEmitterMixin":"lib/model/baked/MeshEmitter",
                "TransformingVertexConsumerMixin":"lib/model/baked/TransformingVertexConsumer"}
    require(set(required) <= set(cfg["client"]), "Native Flywheel mixin set changed")
    for short, target in required.items():
        cls = renderer.getclass(NATIVE+"mixin/"+short)
        owner = FLW+target
        flywheel.getclass(owner)
        require(owner.encode() in cls.pool or ("L"+owner+";").encode() in cls.pool,
                "Unexpected Flywheel mixin target: "+short)
    for mode in ("indirect","instancing"):
        for extension in ("vert","frag"):
            require(renderer.read(f"assets/celeritas/flywheel/internal/{mode}/main.{extension}"),
                    "Empty native shader")
    renderer.getclass(IRIS+"Iris").need_call("onEarlyInitialize","()V",Member(BACKEND,"init","()V",10))
    b = renderer.getclass(BACKEND)
    b.need_method("init","()V")
    b.need_method("isCurrentBackend",f"(L{FBE};)Z")
    renderer.getclass(NATIVE+"Colorwheel").need_method("isFlywheelLoaded","()Z")
    renderer.getclass(IRIS+"api/v0/IrisApi").need_method("isShaderPackInUse","()Z")
    for field in ("IRIS_INDIRECT","IRIS_INSTANCING"):
        require(b.fields[(field,f"L{FBE};")][0]&9==9, "Missing public native backend "+field)
    flywheel.getclass(MANAGER).need_method("currentBackend",f"()L{FBE};")
    flywheel.getclass(MANAGER).need_method("isBackendOn","()Z")
    refs = set()
    for owner in (BACKEND, NATIVE+"ClrwlRenderPasses"):
        refs.update(check_links(renderer.getclass(owner),flywheel.getclass,(FLW,)))
    require(len(refs)>=10,"Native backend API changed")
    return len(refs)


def event_binding(renderer, fw):
    """Verify the expected post-remap callback, including LambdaMetafactory descriptors."""
    require(fw.sha in VERSIONS, "Unexpected Flywheel")
    original = fw.getclass(HOOK)
    fixed, count = original.remap({API+"eventbus/": NEW+"eventbus/"})
    require(count==6 and (API+"eventbus/").encode() not in fixed.data, "Flywheel event ABI drift")
    sig = f"(L{NEW}eventbus/EmbeddiumEvent;)V"
    require(sig.encode() in fixed.pool, "Missing erased lambda type")
    renderer.getclass(NEW+"eventbus/EventHandlerRegistrar$Handler").need_method("acceptEvent",sig)
    refs = check_links(fixed,renderer.getclass,(CEL,TAU))
    require(len(refs)==4 and {r.name for r in refs}=={"BUS","getDataBuilder","addListener","removeBlockEntitiesIf"},
            "Unexpected Flywheel event contract")
    flag = LEGACY_PATCH+"$Service"
    if any(name.startswith(LEGACY_PATCH) for name in renderer.names):
        service = renderer.getclass(flag)
        mapper = renderer.getclass(LEGACY_PATCH+"$LegacyAddonRemapper")
        installer = renderer.getclass(IMPL+"mixin/SodiumMixinPlugin")
        require(FC.encode() in service.pool and b"startsWith" in service.pool and
                (API+"eventbus/").encode() in mapper.pool and (NEW+"eventbus/").encode() in mapper.pool and
                LEGACY_PATCH.replace("/",".").encode() in installer.pool and b"install" in installer.pool,
                "Unrecognized native legacy adapter; refusing a second patch")
        renderer.getclass(LEGACY_PATCH).need_method("install","()V")
        return "native-remapper",fixed
    require(API+"eventbus/EventHandlerRegistrar.class" not in renderer.names, "Unreviewed old bus alias")
    return "direct-binding",fixed


def verify_backend(renderer, wheels, loader):
    for outer,fw in wheels.pairs:
        validate_pair(outer,fw)
    require((VANILLIN not in {o.sha for o,_ in wheels.pairs}) or wheels.flywheel.sha==FLYWHEEL_107,
            "Resolved Flywheel cannot satisfy Vanillin")
    sprites = vanillin_edits(wheels.outer,renderer,loader) if wheels.outer.sha==VANILLIN else {}
    if wheels.colorwheel:
        cw = wheels.colorwheel
        require(cw.sha==COLORWHEEL, "Unreviewed Colorwheel")
        ids,meta = cw.metadata("neoforge")
        require(ids["colorwheel"][1]=="1.3.3+mc1.21.1" and
                any(d["modId"]=="iris" and d["type"]=="required" and d["versionRange"]=="[1.8.0,)"
                    for d in meta["dependencies"]["colorwheel"]), "Unexpected external shader requirement")
        configs = [json.loads(cw.read(m["config"])) for m in meta["mixins"]]
        names = {x for cfg in configs for group in ("client","mixins") for x in cfg[group]}
        require({"iris.IrisRenderingPipelineMixin","flw.v10006.MeshEmitterManagerMixin",
                 "create.ClientEventsMixin"} <= names, "Unexpected standalone Colorwheel setup")
    members = _native(renderer,wheels.flywheel,loader)
    route, fixed = event_binding(renderer,wheels.flywheel)
    for outer,fw in wheels.companions:
        secondary, other = event_binding(renderer,fw)
        require(secondary==route and other.data==fixed.data and _native(renderer,fw,loader)==members,
                "Flywheel backend or event binding differs by host")
    return {**wheels.summary(),"mode":"integrated-colorwheel-derived","event_binding":route,
            "sprites":{key:digest(value) for key,value in sprites.items()},
            "checked_backend_members":members,"external_action":"exclude-from-new-profile" if wheels.colorwheel else "absent",
            "warning":"Not a Colorwheel mod ID/API substitute. Check actual backend with shaders in game."}, fixed


def stage_wheels(wheels, result, evidence, fixed, renderer=None, loader="neoforge"):
    """Never install standalone Colorwheel. Retain JarJar declarations, don't flatten providers."""
    route = evidence["event_binding"]
    require(route in {"native-remapper","direct-binding"}, "Unknown Flywheel route")
    files = {}
    for outer,inner in wheels.pairs:
        validate_pair(outer,inner)
        nested = outer.sha in HOSTS
        if nested:
            mod,v,path,_,_ = HOSTS[outer.sha]
            name = f"{mod}-1.21.1-{v}.jar"
        else:
            name = "flywheel-neoforge-1.21.1-1.0.6.jar"
        out = result/name
        require(not out.exists(),"Wheel output collision")
        edits = {}
        if outer.sha==VANILLIN:
            require(renderer is not None, "Vanillin needs verified SpriteUtil")
            edits = vanillin_edits(outer,renderer,loader)
            require(evidence.get("sprites")=={k:digest(v) for k,v in edits.items()},
                    "Unverified sprite adapter")
        if route=="direct-binding":
            expected,_ = inner.getclass(HOOK).remap({API+"eventbus/":NEW+"eventbus/"})
            require(expected.data==fixed.data,"Unverified Flywheel event adapter")
            if nested:
                with TemporaryDirectory() as d:
                    changed = inner.derive(Path(d)/"flywheel.jar",{HOOK+".class":fixed.data})
                    edits[path] = changed.data
            else:
                edits[HOOK+".class"] = fixed.data
        if edits:
            built = outer.derive(out,edits)
            require(all(built.read(k)==v for k,v in edits.items()),"Wheel verification failed")
        else:
            with out.open("xb") as stream:
                stream.write(outer.data)
            require(Jar(out).sha==outer.sha,"Unchanged wheel copy mismatch")
        files[name] = {"sha256":digest(out.read_bytes()),"changes":sorted(edits)}
    evidence["outputs"] = files
    evidence["staged"] = next(iter(files))
    evidence["output_sha256"] = files[evidence["staged"]]["sha256"]
