"""Materialize one exact, reversible client profile. Never write to a live mods folder."""
from __future__ import annotations
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from .classfile import Refused, require, check_links
from .jars import ROOT, TARGETS, VERSION, ID, UPSTREAM, Jar, digest
from . import wheels as wh, pack_hooks as pack, fast_options as fast, world_hooks as world
from . import modern_hooks as modern, entity_hooks as entity, cap_hook as cap, etf_hook as etf
from .profiles import (MARKERS, PROFILES, BRIDGE, CEL, TAU, SODIUM, LEGACY, BLOCK, COO,
                       renderer_identity, identify, prepare)

SSPB = "celeritasbridge.sspb.options"
RENDERHOOKS = ID+".renderhooks.mixins.json"
SSPB_RETIRED_MIXINS = "celeritasbridge.sspb.mixins.json"
BASE_PACKAGE = "dev.glitchslayed.celeritasbridge"
ENTRYPOINT = {"forge": "ForgeClient", "neoforge": "NeoClient", "fabric": "FabricClient"}


def command(args, cwd, *, capture=False):
    result = subprocess.run([str(a) for a in args], cwd=cwd, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def check_head():
    branch = "refs/heads/" + UPSTREAM["branch"]
    result = command(["git", "ls-remote", "--exit-code", UPSTREAM["repository"], branch], ROOT, capture=True)
    head, ref = result.split()
    require(ref == branch and re.fullmatch("[0-9a-f]{40}", head), "Cannot determine official HEAD")
    require(head == UPSTREAM["reviewed"],
            f"New upstream commit {head}. Review the affected source and ABI, update upstream.json "
            "and rerun regression tests. No stale build was used.")
    return head


def gradle_path(repo):
    return repo / ("gradlew.bat" if os.name == "nt" else "gradlew")


def build_renderer(repo: Path, target: str, commit: str):
    command(["git", "clone", "--single-branch", "--branch", UPSTREAM["branch"],
             UPSTREAM["repository"], repo], ROOT)
    actual = command(["git", "rev-parse", "HEAD"], repo, capture=True)
    require(actual == commit and actual == UPSTREAM["reviewed"], "Celeritas changed while fetching")
    mc = target.split("-")[0]
    command([gradle_path(repo), "--no-daemon", "-Pceleritas_target_versions=" + mc, "packageJar"], repo)
    matches = []
    for jar_path in sorted((repo / "build/libs").rglob("*.jar")):
        if jar_path.name.endswith(("-sources.jar", "-javadoc.jar", "-dev-shadow.jar")):
            continue
        jar = Jar(jar_path)
        if jar.manifest.get("Stonecutter-Node-Project") != target:
            continue
        if not ({"META-INF/mods.toml", "META-INF/neoforge.mods.toml", "fabric.mod.json"} & jar.names):
            continue
        renderer_identity(jar, target)
        matches.append(jar)
    require(len(matches) == 1, f"Expected exactly one official {target} package; found {len(matches)}")
    return matches[0]


def classify(paths, target):
    result = []
    for path in paths:
        jar = Jar(path)
        profile = identify(jar, target)
        require(all(p.key != profile.key for p, _ in result), "Duplicate addon input: " + profile.key)
        result.append((profile, jar))
    return result


def generated_resources(dest: Path, target: str, version: str, renderer: Jar, inputs, wheels=None):
    mc, loader = target.split("-")
    config = TARGETS[target]
    keys = [p.key for p, _ in inputs if p.action in ("adapt","retain")]
    keys.extend(pack.extra_keys(keys,renderer))
    if "bits" in keys:
        require(wheels and "create" in wheels.hosts,"Bits 'n' Tracks requires the verified Create wheel route")
    if wheels:
        require(target==wh.TARGET, "Wrong loader for wheel handoff")
        keys.append("native-wheels")
    dest.mkdir(parents=True)
    lock = {"target":target, "commit":UPSTREAM["reviewed"], "renderer":renderer.sha,
            "profiles":",".join(sorted(keys)), "version":version}
    for profile, addon in inputs:
        lock["addon." + profile.key] = addon.sha
    witnesses = set(MARKERS)
    if fast.MOD in keys:
        stock = next(j for p,j in inputs if p.key==fast.MOD)
        _,rows = fast.inspect(stock)
        (dest/fast.RESOURCE).write_text("".join("|".join(row)+"\n" for row in rows),encoding="utf-8")
        witnesses.update((fast.GUI,fast.CONTROLLER))
        for name in (fast.CFG,fast.THREADS,fast.PAGE):
            lock["class."+name.replace("/",".")] = digest(stock.getclass(name).data)
    if "cwb" in keys:
        (dest/"celeritasbridge.cwb").write_bytes(b"window-settings\n")
        witnesses.update((pack.GROUP,pack.BUILD,pack.PAGES))
        addon = next(j for p,j in inputs if p.key=="cwb")
        for owner in (pack.WINDOW,pack.MODE):
            lock["class."+owner.replace("/",".")] = digest(addon.getclass(owner).data)
    if "remi" in keys:witnesses.add(pack.remi_owner(renderer))
    if "seamless" in keys:
        (dest/"celeritasbridge.seamless").write_bytes(b"general-settings\n")
        witnesses.update((pack.GENERAL,pack.PAGES))
        addon = next(j for p,j in inputs if p.key=="seamless")
        lock["class."+pack.SEAMLESS.replace("/",".")] = digest(addon.getclass(pack.SEAMLESS).data)
    if "terrain" in keys: witnesses.add(BLOCK)
    if "polytone" in keys:witnesses.update((BLOCK,modern.CONTEXT,modern.TINT))
    if "supplementaries" in keys:witnesses.update((world.RENDER,world.QUAD,world.MODE,modern.COLOR))
    for key in set(keys) & world.CONFIGS.keys():
        stock = next(j for p,j in inputs if p.key==key)
        owners = (world.MANAGER,world.POLY+"Polytone") if key=="polytone" else (world.MOD_FLUIDS,)
        for owner in owners:
            lock["class."+owner.replace("/",".")] = digest(stock.getclass(owner).data)
    if "bits" in keys: witnesses.update((pack.NATIVE+pack.PAGE,pack.HAND,pack.API))
    if wheels:
        (dest / wh.FLAG).write_text("integrated-only\n", encoding="ascii")
        witnesses.update((wh.BACKEND,wh.NATIVE+"Colorwheel",wh.EVENT,wh.IRIS+"api/v0/IrisApi"))
        lock["addon.flywheel"] = wheels.flywheel.sha
        lock["class."+wh.MANAGER.replace("/",".")] = digest(wheels.flywheel.getclass(wh.MANAGER).data)
        for host,(_,jar) in wheels.hosts.items():
            lock["addon."+host] = jar.sha
        if "vanillin" in wheels.hosts:
            witnesses.add(wh.SPRITE)
    witnesses.update(modern.witnesses(keys) | entity.witnesses(keys) | cap.witnesses(keys) | etf.witnesses(keys))
    if "etf" in keys:
        addon = next(jar for p,jar in inputs if p.key=="etf")
        for owner in (etf.STATE,etf.STOCK_PART,etf.UTIL,etf.PROVIDER):
            lock["class."+owner.replace("/",".")] = digest(addon.getclass(owner).data)
    for key in (set(keys) & modern.CONFIGS.keys()):
        addon = next(jar for profile,jar in inputs if profile.key==key)
        _,package,_,names = modern.CONFIGS[key]
        for name in names:
            owner = package + name.replace(".","/")
            lock["class."+owner.replace("/",".")] = digest(addon.getclass(owner).data)
    if "emf" in keys:
        addon = next(jar for p,jar in inputs if p.key=="emf")
        lock["class."+entity.EMF_WRITE.replace("/",".")] = digest(addon.getclass(entity.EMF_WRITE).data)
    if "coo" in keys:
        witnesses.update([BLOCK, CEL + "api/vertex/buffer/VertexBufferWriter", CEL + "impl/util/ModelQuadUtil"])
    if "cable" in keys:
        witnesses.add(CEL + "api/ChunkMeshEvent")
    for owner in sorted(witnesses):
        lock["class." + owner.replace("/", ".")] = digest(renderer.getclass(owner).data)
    (dest / "celeritasbridge.lock").write_text("".join(f"{k}={v}\n" for k,v in lock.items()), encoding="ascii")
    if loader == "fabric":
        fabric = {"schemaVersion":1, "id":ID, "version":VERSION, "name":"Celeritas Bridge",
                  "environment":"client", "license":"All Rights Reserved",
                  "entrypoints":{"client":[BASE_PACKAGE + ".FabricClient"]},
                  "depends":{"minecraft":mc, "fabricloader":">=" + config["loader"], "embeddium":"=" + version},
                  "breaks":{"sodium":"*"}}
        fabric["depends"].update({p.mod:"="+p.version for p,_ in inputs if p.action in ("retain","adapt")})
        mixins = modern.hooks(keys)
        if mixins:
            require(mixins==modern.GENERATED["emf"],"Unreviewed Fabric hook")
            fabric["mixins"]=[{"config":RENDERHOOKS,"environment":"client"}]
            cfg = {"required":True,"minVersion":"0.8","compatibilityLevel":"JAVA_"+str(config["java"]),
                   "package":BASE_PACKAGE+".renderhooks","client":mixins,
                   "injectors":{"defaultRequire":1}}
            (dest/RENDERHOOKS).write_text(json.dumps(cfg,indent=2)+"\n",encoding="utf-8")
        (dest / "fabric.mod.json").write_text(json.dumps(fabric, indent=2) + "\n", encoding="utf-8")
        return
    (dest / "META-INF").mkdir()
    neo = loader == "neoforge"
    metadata = f'''modLoader="javafml"
loaderVersion="[{config["loader"]},)"
license="All Rights Reserved"
[[mods]]
modId="{ID}"
version="{VERSION}"
displayName="Celeritas Bridge"
description="Client-only, exact-build compatibility adapters for Celeritas."
'''
    mixins = modern.hooks(keys)
    if mixins:
        require(neo and mc=="1.21.1", "Render hooks are NeoForge 1.21.1 only")
        cfg = {"required":True,"minVersion":"0.8","compatibilityLevel":"JAVA_21",
               "package":BASE_PACKAGE+".renderhooks","client":mixins,
               "injectors":{"defaultRequire":1}}
        (dest / RENDERHOOKS).write_text(json.dumps(cfg,indent=2)+"\n",encoding="utf-8")
        metadata += f'\n[[mixins]]\nconfig="{RENDERHOOKS}"\n'
    if "sspb" in keys:
        require(neo, "SSPB profile is NeoForge only")
        (dest / SSPB).write_text("settings-only\n", encoding="ascii")
    kind = 'type="required"' if neo else "mandatory=true"
    deps = [("minecraft", f"[{mc}]"), ("embeddium", f"[{version}]")]
    deps += [(p.mod, f"[{p.version}]") for p, _ in inputs if p.action in ("adapt","retain")]
    if wheels:
        deps.append(("flywheel","["+wh.VERSIONS[wheels.flywheel.sha]+"]"))
        deps.extend((host,"["+v+"]") for host,(v,_) in wheels.hosts.items())
        for blocked in sorted(wh.COMPETING):
            metadata += f'\n[[dependencies.{ID}]]\nmodId="{blocked}"\ntype="incompatible"\nversionRange="[0,)"\nordering="NONE"\nside="CLIENT"\n'
    for mod, constraint in deps:
        metadata += f'\n[[dependencies.{ID}]]\nmodId="{mod}"\n{kind}\nversionRange="{constraint}"\nordering="NONE"\nside="CLIENT"\n'
    if neo:
        metadata += f'\n[[dependencies.{ID}]]\nmodId="sodium"\ntype="incompatible"\nversionRange="[0,)"\nordering="NONE"\nside="CLIENT"\n'
    name = "neoforge.mods.toml" if neo else "mods.toml"
    (dest / "META-INF" / name).write_text(metadata, encoding="utf-8")


def compile_bridge(repo: Path, work: Path, target: str, renderer: Jar, inputs, plans, wheels=None):
    # A fresh input directory prevents stale adapter classes crossing builds.
    stage = work / "input"
    libs = stage / "classpath"
    libs.mkdir(parents=True)
    (libs / "renderer.jar").write_bytes(renderer.data)
    if wheels:
        (libs / "flywheel.jar").write_bytes(wheels.flywheel.data)
    for profile, jar in inputs:
        if profile.key in ("sspb", "coo", "bits", "cwb", "seamless",fast.MOD) or profile.key in modern.GENERATED:
            (libs / (profile.key + ".jar")).write_bytes(jar.data)
    generated_resources(stage / "generated", target, renderer_identity(renderer, target), renderer, inputs, wheels)
    # Match the actually staged API-bearing addon classes, not only the renderer.
    with (stage / "generated" / "celeritasbridge.lock").open("a", encoding="ascii") as lock:
        for profile, jar, changes, _ in plans:
            for path, data in sorted(changes.items()):
                if path.endswith(".class") and "/mixin/" not in path:
                    owner = path[:-6].replace("/", ".")
                    lock.write(f"class.{owner}={digest(data)}\n")
            if profile.key == "sspb":
                owner = "rynnavinx/sspb/common/client/SSPBClientMod"
                lock.write(f"class.{owner.replace('/', '.')}={digest(jar.getclass(owner).data)}\n")
    cmd = [gradle_path(repo), "-p", ROOT, "--no-daemon", "--no-configuration-cache",
           f":client:{target}:clean", f":client:{target}:jar"]
    command(cmd, ROOT)
    bridge = Jar(ROOT / "build" / "verified" / target / f"celeritasbridge-{target}-{VERSION}.jar")
    for file in (stage / "generated").rglob("*"):
        if file.is_file():
            require(bridge.read(file.relative_to(stage / "generated").as_posix()) == file.read_bytes(),
                    f"Stale generated file: {file.name}")
    return bridge


def check_bridge(bridge, target, renderer, inputs, wheels=None):
    mc, loader = target.split("-")
    ids, _ = bridge.metadata(loader)
    require(ids == {ID:("Celeritas Bridge", VERSION)}, "Unexpected bridge identity")
    bridge.getclass(BRIDGE + ENTRYPOINT[loader])
    bridge.getclass(BRIDGE + "Guard")
    selected = {p.key for p, _ in inputs}
    addon_classpaths = {p.key: jar for p,jar in inputs}
    if wheels:
        require(bridge.read(wh.FLAG)==b"integrated-only\n", "Bad wheel marker")
        bridge.getclass(BRIDGE+"wheels/WheelListener").need_method("register","()V")
        probe = bridge.getclass(BRIDGE+"wheels/WheelStatus")
        probe.need_method("sample","()V")
        check_links(probe,renderer.getclass,(wh.IRIS,))
        check_links(probe,wheels.flywheel.getclass,(wh.FLW,))
    else:
        require(wh.FLAG not in bridge.names and not any(n.startswith(BRIDGE+"wheels/") for n in bridge.names),
                "Unexpected Flywheel adapter in another profile")
    if "seamless" in selected:
        require(bridge.read("celeritasbridge.seamless")==b"general-settings\n","Missing Seamless options marker")
        bridge.getclass(BRIDGE+"seamless/SeamlessOptions").need_method("register","()V")
    if fast.MOD in selected:
        require(bridge.read(fast.RESOURCE),"Missing FastChunkGen controls")
        bridge.getclass(BRIDGE+"fastchunkgen/FastOptions").need_method("register","()V")
    else:
        require(fast.RESOURCE not in bridge.names and not any(n.startswith(BRIDGE+"fastchunkgen/") for n in bridge.names),
                "Unexpected FastChunkGen code on this node")
    if "cwb" in selected:
        require(bridge.read("celeritasbridge.cwb")==b"window-settings\n","Wrong CWB marker")
        bridge.getclass(BRIDGE+"cwb/WindowOptions").need_method("register","()V")
    else:
        require("celeritasbridge.cwb" not in bridge.names and not any(n.startswith(BRIDGE+"cwb/") for n in bridge.names),
                "Unexpected CWB code on this node")
    if "coo" in selected:
        bridge.getclass(BRIDGE + "coo/CooOptions").need_method("register", "()V")
        bridge.getclass(BRIDGE + "coo/QuadBridge").need_method("markSpriteActive", "(Ljava/lang/Object;)V")
    if "sspb" in selected:
        bridge.getclass(BRIDGE + "sspb/ShadowOptions").need_method("register", "()V")
        require(bridge.read(SSPB) == b"settings-only\n", "Missing SSPB settings marker")
    require(SSPB_RETIRED_MIXINS not in bridge.names and
            not any(name.startswith(BRIDGE + "sspb/mixin/") for name in bridge.names),
            "SSPB renderer lighting is disabled")
    selected.update(pack.extra_keys(selected,renderer))
    mixins = modern.hooks(selected)
    if mixins:
        cfg = json.loads(bridge.read(RENDERHOOKS))
        require(cfg["required"] and cfg["client"]==mixins, "Wrong render hook config")
        for mixin in mixins:
            bridge.getclass(BRIDGE+"renderhooks/"+mixin.replace(".","/"))
    else:
        require(RENDERHOOKS not in bridge.names, "Unexpected render hooks")
    hook_prefixes = {"polytone":world.POLY, "supplementaries":world.SUPP, "seamless":pack.SEAM,fast.MOD:fast.BASE, "cwb":pack.CWB, "bits":pack.BITS, "copycats":modern.CC, "moreculling":modern.MORE, "fwa":modern.FWA,
                     "emf":entity.EMF, "fpscap":cap.STOCK, "etf":entity.ETF}
    for name in sorted(bridge.names):
        if not name.endswith(".class"):
            continue
        require(name.startswith(BRIDGE), "Unexpected bundled dependency: " + name)
        cls = bridge.getclass(name[:-6])
        require(cls.major <= TARGETS[target]["java"] + 44, "Wrong Java class version")
        check_links(cls, renderer.getclass, (CEL, TAU))
        if name.startswith(BRIDGE+"renderhooks/bits"):
            check_links(cls,renderer.getclass,(pack.IRIS,))
        if name.startswith(BRIDGE+"renderhooks/emf/"):
            check_links(cls,renderer.getclass,(entity.IRIS_API,))
        targets = {"coo":COO,"sspb":"rynnavinx/sspb/",**hook_prefixes}
        for key, prefix in targets.items():
            if key in addon_classpaths:
                check_links(cls, addon_classpaths[key].getclass, (prefix,))
            else:
                require(prefix.encode() not in cls.data, "Unexpected linkage to " + key)
    return len(bridge.classes)


def check_output(derivative, profile, changes, renderer, bridge):
    loader = profile.target.split("-")[1]
    ids, meta = derivative.metadata(loader)
    require(set(ids) == {profile.mod} and ids[profile.mod][1] == profile.version, "Addon identity changed")
    if profile.key=="etf":
        cfg = json.loads(derivative.read(etf.STOCK_CONFIG))
        require("MixinModelPart" not in cfg["client"] and "mods.sodium.MixinModelPartSodium" in cfg["client"],
                "Unexpected ETF ModelPart registration")
    if profile.key in world.CONFIGS:
        config,_,hook = world.CONFIGS[profile.key]
        require(hook not in json.loads(derivative.read(config))["client"],"Duplicate world-rendering hook")
    if profile.key in modern.CONFIGS:
        config,_,scope,old = modern.CONFIGS[profile.key]
        require(not set(json.loads(derivative.read(config))[scope]) & old.keys(),
                "Retired stock mixin still registered")
    if profile.key in modern.GENERATED:
        cfg = json.loads(bridge.read(RENDERHOOKS))
        require(set(modern.GENERATED[profile.key]) <= set(cfg["client"]), "Required bridge render hook missing")
    if profile.key=="seamless":
        require("SodiumGameOptionPagesMixin" not in json.loads(derivative.read(pack.SEAM_CONFIG))["mixins"],
                "Old Seamless hook still active")
    if loader=="fabric":
        require(profile.key=="emf" and meta["depends"][ID]=="="+VERSION,
                "Missing Fabric bridge dependency")
    elif profile.key in {"coo", "sspb","bits","terrain","seamless","remi"} or profile.key in modern.GENERATED:
        deps = meta["dependencies"][profile.mod]
        require(any(x["modId"] == ID and x["versionRange"] == f"[{VERSION}]" for x in deps),
                "Adapter dependency missing")
    if profile.key == "sspb":
        require(not any(x["modId"] == "sodium" for x in deps), "SSPB dependency not migrated")
        require(SSPB in bridge.names, "Missing required SSPB options companion")
        for name in ("minecraft/AmbientOcclusionFaceAccessor", "minecraft/ModelBlockRendererAccessor",
                     "minecraft/frapi/ModelBlockRendererMixin"):
            derivative.getclass("rynnavinx/sspb/common/mixin/" + name)
    links = set()
    for name in changes:
        if name.endswith(".class"):
            cls = derivative.getclass(name[:-6])
            links.update(check_links(cls, renderer.getclass, (TAU,CEL)))
            links.update(check_links(cls, bridge.getclass, (BRIDGE,)))
    return len(links)


def build(target: str, paths, output: Path, wheel_mods=None, fastchunkgen=None, fastchunkgen_sha256=None):
    require(not output.exists(), "Pick a new empty output path, never an existing instance")
    require(output.name.lower() != "mods", "Stage outside the mods directory")
    require(output.parent.is_dir(), "Create the output parent first")
    inputs = classify(paths, target)
    if fastchunkgen is not None or fastchunkgen_sha256 is not None:
        require(fastchunkgen and fastchunkgen_sha256,"Provide both FastChunkGen path and its known local SHA-256")
        stock = Jar(fastchunkgen)
        p,_ = fast.local_profile(stock,target,fastchunkgen_sha256)
        inputs.append((p,stock))
    wheels = wh.require_inputs(target,wheel_mods,inputs) if wheel_mods is not None else None
    if any(p.key=="bits" for p,_ in inputs):
        require(wheels and "create" in wheels.hosts, "Pass --wheel-mods with the reviewed Create 6.0.10 input")
        missing = wh.BITS_INPUTS.difference(wheels.inspected_inputs)
        require(not missing, "Inspect all required Bits 'n' Tracks providers in --wheel-mods first: "+", ".join(sorted(missing)))
    if wheels:
        require(not output.resolve().is_relative_to(wheel_mods.resolve()), "Stage outside the input directory")
    commit = check_head()
    # Each invocation has its own clean renderer checkout. A per-node lock
    # additionally prevents racing two clients of the same Gradle node.
    work = ROOT / "work" / target
    work.parent.mkdir(parents=True, exist_ok=True)
    require(not work.exists(), f"Node busy or interrupted: {target}. Inspect work/ before retrying.")
    work.mkdir()
    try:
        with TemporaryDirectory(prefix="upstream-", dir=work) as tmp, \
             TemporaryDirectory(prefix=".celeritasbridge-stage-", dir=output.parent) as stage:
            repo = Path(tmp) / "celeritas"
            renderer = build_renderer(repo, target, commit)
            plans = []
            for profile,jar in inputs:
                planner = fast.plan if profile.key==fast.MOD else prepare
                plans.append((profile,jar,*planner(profile,jar,renderer)))
            if wheels:
                evidence, binding = wh.verify_backend(renderer,wheels,"neoforge")
            bridge = compile_bridge(repo, work, target, renderer, inputs, plans, wheels)
            class_count = check_bridge(bridge, target, renderer, inputs, wheels)
            result = Path(stage) / "result"
            result.mkdir()
            report = {"target":target, "commit":commit, "renderer_sha256":renderer.sha,
                      "bridge_classes":class_count, "addons":[], "game_launch":"not run"}
            (result / renderer.path.name).write_bytes(renderer.data)
            (result / bridge.path.name).write_bytes(bridge.data)
            if wheels:
                wh.stage_wheels(wheels,result,evidence,binding,renderer)
                report["native_wheels"] = evidence
            for profile, jar, edits, evidence in plans:
                item = {"mod":profile.mod, "version":profile.version, "action":profile.action,
                        "input_sha256":jar.sha, "reason":profile.rationale, **evidence}
                if profile.action=="retain" or (profile.key=="remi" and evidence.get("stock_archive")):
                    item["action"]="retain"
                    require(not edits,"Retained add-on must not be rewritten")
                    dest = result / f"{profile.mod}-{profile.version}.jar"
                    with dest.open("xb") as dest_file:
                        dest_file.write(jar.data)
                    require(Jar(dest).sha==jar.sha,"Stock copy mismatch")
                    item["output_sha256"]=jar.sha
                elif edits:
                    dest = result / f"{profile.mod}-{profile.version}-celeritasbridge-{target}.jar"
                    derived = jar.derive(dest, edits)
                    item["symbols_checked"] = check_output(derived, profile, edits, renderer, bridge)
                    item["output_sha256"] = derived.sha
                report["addons"].append(item)
            report["files"] = {p.name:digest(p.read_bytes()) for p in sorted(result.glob("*.jar"))}
            (result / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            if wheels:
                latest = wh.require_inputs(target,wheel_mods,inputs)
                require(latest.summary()==wheels.summary(), "Wheel inputs changed during the build")
            require(commit == check_head(), "Upstream changed during the build")
            require(not output.exists(), "Output path was taken")
            result.rename(output)
            return report
    finally:
        # TemporaryDirectory owns all mutable data. Only unlink files this tool
        # created under work/<target>/input, never any user-supplied path.
        import shutil
        generated = work / "input"
        if generated.is_dir() and not generated.is_symlink():
            shutil.rmtree(generated)
        work.rmdir()
