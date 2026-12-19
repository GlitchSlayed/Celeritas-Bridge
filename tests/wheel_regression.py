#!/usr/bin/env python3
"""Private fixtures only. No client, loader, networking, or redistribution."""
from __future__ import annotations
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge import wheels as wh
from celeritasbridge.classfile import ClassFile, Refused, check_links, require
from celeritasbridge.jars import ROOT, Jar, digest
from celeritasbridge.profiles import BRIDGE, renderer_identity
from celeritasbridge.staging import generated_resources

POSITIVE = "17b94c2001f16cac149c496f41c9033f78acfe6f1a9a61ebbc44495fa7bcb75e"
NEGATIVE = "c6c6c1dd9e3c388a613f207505e0bccc483bac74fd76eca0420621f1a8664651"


def need_refusal(fn):
    try:
        fn()
    except Refused:
        return
    raise AssertionError("Unexpected acceptance")


def status_test(root, renderer, wheel):
    classes = root/"probe"
    classes.mkdir()
    cp = os.pathsep.join([str(renderer.path),str(wheel.path)])
    source = ROOT/"adapters/wheels/java"/(BRIDGE+"wheels/WheelStatus.java")
    subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-proc:none","-d",classes,
                    "-classpath",cp,source,ROOT/"tests/wheels/WheelStatusTest.java"],check=True)
    subprocess.run(["java","-Xverify:all","-cp",os.pathsep.join([str(classes),cp]),
                    "dev.glitchslayed.celeritasbridge.wheels.WheelStatusTest"],check=True)
    cls = ClassFile((classes/(BRIDGE+"wheels/WheelStatus.class")).read_bytes())
    require(len(check_links(cls,renderer.getclass,(wh.IRIS,)))>=5,"Missing shader refs")
    require(len(check_links(cls,wheel.getclass,(wh.FLW,)))==2,"Missing Flywheel refs")


def verify(folders):
    wanted = {POSITIVE,NEGATIVE,wh.CREATE,wh.COLORWHEEL}
    source = {}
    for folder in folders:
        for file in folder.glob("*.jar"):
            if not file.is_file() or file.stat().st_size > 21*1024**2: continue
            sha = digest(file.read_bytes())
            if sha in wanted: source[sha]=file
    require(set(source)==wanted, "Missing inputs: "+str(wanted-set(source)))
    print("Historical ABI tests only. Neither reference can pass a release build.", flush=True)
    with TemporaryDirectory() as d:
        tmp = Path(d)
        folder = tmp/"input"
        folder.mkdir()
        create = folder/"example.jar"
        external = folder/"external.jar"
        shutil.copyfile(source[wh.CREATE],create)
        shutil.copyfile(source[wh.COLORWHEEL],external)
        w = wh.require_inputs(wh.TARGET,folder)
        require(w.nested and w.flywheel.sha==wh.FLYWHEEL and w.scanned==5,"Nested inventory mismatch")
        older = Jar(source[NEGATIVE])
        newer = Jar(source[POSITIVE])
        for r in (older,newer):
            need_refusal(lambda:renderer_identity(r,"1.20.1-forge"))
        need_refusal(lambda:wh.verify_backend(older,w,"forge"))
        report,fixed = wh.verify_backend(newer,w,"forge")
        require(report["event_binding"]=="native-remapper" and report["checked_backend_members"]==14,
                "Incorrect historical backend linkage")
        print("14 native Flywheel symbols, four event symbols, five mixin target owners and four shader assets")
        current = tmp/"native"
        current.mkdir()
        wh.stage_wheels(w,current,report,fixed)
        require(len(list(current.iterdir()))==1 and report["output_sha256"]==wh.CREATE,
                "Standalone Colorwheel was copied or Create modified")
        generated_resources(tmp/"generated",wh.TARGET,"2.6.0-dev",newer,[],w)
        meta = tomllib.loads((tmp/"generated/META-INF/neoforge.mods.toml").read_text())
        deps = meta["dependencies"]["celeritasbridge"]
        require({x["modId"] for x in deps if x["type"]=="incompatible"}==wh.COMPETING|{"sodium"},
                "Missing duplicate provider block")
        require({x["modId"] for x in deps if x["type"]=="required"}>={"flywheel","create"},"Missing owner")
        print("Exact Create retained byte-for-byte; no standalone Colorwheel staged; provider conflicts declared")

        # Isolate the direct route by simulating absence of the native remapper; never use
        # the historical reference as a Minecraft 1.21.1 renderer or mutate its JAR.
        class WithoutRemapper:
            names = {s for s in newer.names if not s.startswith(wh.LEGACY_PATCH)}
            getclass = newer.getclass
        route,preview = wh.event_binding(WithoutRemapper,w.flywheel)
        require(route=="direct-binding" and preview.data==fixed.data,"Wrong mapping")
        alternative=tmp/"alternative"
        alternative.mkdir()
        record={"event_binding":route}
        wh.stage_wheels(w,alternative,record,preview)
        parent = Jar(alternative/record["staged"])
        changed = Jar.from_bytes(wh.NEST,parent.read(wh.NEST))
        require(changed.read(wh.HOOK+".class")==preview.data and changed.archive.testzip() is None,
                "Missing nested event patch")
        require(parent.archive.testzip() is None,"Broken outer archive")
        require(changed.read("META-INF/neoforge.mods.toml")==w.flywheel.read("META-INF/neoforge.mods.toml"),
                "Flywheel metadata changed")
        require(parent.read("META-INF/jarjar/metadata.json")==w.outer.read("META-INF/jarjar/metadata.json"),
                "JarJar metadata changed")
        print("Simulated no-remapper path: six constants changed in one nested class; both archives verified")
        standalone = tmp/"standalone"
        standalone.mkdir()
        (standalone/"wheel.jar").write_bytes(w.flywheel.data)
        bare = wh.require_inputs(wh.TARGET,standalone)
        require(not bare.nested and not bare.colorwheel,"Standalone not recognized")
        stage = tmp/"standalone-out"
        stage.mkdir()
        wh.stage_wheels(bare,stage,record,preview)
        require(record["output_sha256"]==changed.sha,"Standalone and nested mappings differ")
        status_test(tmp,newer,bare.flywheel)
        (folder/"second.jar").write_bytes(w.flywheel.data)
        need_refusal(lambda:wh.require_inputs(wh.TARGET,folder))
        need_refusal(lambda:wh.require_inputs("1.20.1-forge",standalone))
        with ZipFile(standalone/"consumer.jar","w") as consumer:
            consumer.writestr("META-INF/neoforge.mods.toml",
                  '[[mods]]\nmodId="dependent"\nversion="1"\n[[dependencies.dependent]]\n'
                  'modId="colorwheel"\ntype="required"\n')
        need_refusal(lambda:wh.require_inputs(wh.TARGET,standalone))
        (standalone/"consumer.jar").write_bytes(w.colorwheel.data+b"repack")
        need_refusal(lambda:wh.require_inputs(wh.TARGET,standalone))
        print("Rejected missing integrated backend, duplicate provider, wrong loader, dependent addon and repack")
    require(all(digest(file.read_bytes())==sha for sha,file in source.items()), "Fixture modified")


if __name__=="__main__":
    verify([Path(folder).resolve() for folder in sys.argv[1:]])
