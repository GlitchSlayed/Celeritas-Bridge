#!/usr/bin/env python3
"""Replay exact archive gates and exercise actual adapter methods in isolated doubles."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from celeritasbridge import etf_hook as etf, entity_hooks as entity
from celeritasbridge.classfile import ClassFile, Refused, require, check_links
from celeritasbridge.jars import Jar, ROOT, digest, ID, VERSION
from celeritasbridge.profiles import PROFILES, prepare, renderer_identity
from celeritasbridge.staging import generated_resources, RENDERHOOKS, check_output
from celeritasbridge.wheels import TARGET

REF = "17b94c2001f16cac149c496f41c9033f78acfe6f1a9a61ebbc44495fa7bcb75e"
MIXIN_OPERATION = "com/llamalad7/mixinextras/injector/wrapoperation/Operation.class"
BRIDGE = "dev.glitchslayed.celeritasbridge.renderhooks.etf."


def refusal(fn):
    try:
        fn()
    except Refused:
        return
    raise AssertionError("expected refusal")


def compile_harness(out, etf_jar, mixinextras):
    classes = out/"classes"
    src = out/"src"
    fixture_jars = Jar(mixinextras)
    require(MIXIN_OPERATION in fixture_jars.names,"Expected real MixinExtras API fixture")
    deployed = ROOT/"adapters/renderhooks/java/dev/glitchslayed/celeritasbridge/renderhooks/etf"
    stubs = json.loads((ROOT/"tests/etf/isolated-types.json").read_text())
    source = []
    for qualified, code in stubs.items():
        dest = src/(qualified+".java")
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text("package "+qualified.rsplit("/",1)[0].replace("/",".")+";\n"+code+"\n")
        source.append(dest)
    harness = ROOT/"tests/etf/EtfHarness.java"
    subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-proc:none",
        "-d",classes,"-classpath",mixinextras,*source,*sorted(deployed.glob("*.java")),harness],cwd=out,check=True)
    scope = classes/"dev/glitchslayed/celeritasbridge/renderhooks/etf"
    emitted = [ClassFile(f.read_bytes()) for f in scope.glob("Etf*.class") if f.stem in
            {"EtfBufferState","EtfPartRender","EtfLayerScope"}]
    require(len(emitted)==3,"Missing compiled ETF hook")
    refs=set()
    for cls in emitted:
        refs.update(check_links(cls,etf_jar.getclass,(etf.ETF,)))
    require(len(refs)>=10,"Adapter lost expected real ETF symbols")
    print(f"{len(refs)} adapter references verified against the exact ETF JAR",flush=True)
    subprocess.run(["java","-Xverify:all","-cp",os.pathsep.join((str(classes),str(mixinextras))),
                    BRIDGE+"EtfHarness"],check=True)


def run(addons,archived,mixinextras):
    refs={}
    wanted={entity.ETF_SHA,entity.EMF_SHA,REF}
    for folder in (addons,archived):
        for f in folder.glob("*.jar"):
            if not f.is_file() or f.stat().st_size>10_000_000: continue
            sha=digest(f.read_bytes())
            if sha in wanted: refs[sha]=Jar(f)
    require(refs.keys()==wanted,"Missing exact ETF, EMF, or historical renderer fixture")
    r, stock=refs[REF],refs[entity.ETF_SHA]
    p=next(p for p in PROFILES if p.key=="etf")
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        # Historical Forge fixture is useful only for the ABI/lowering check.
        refusal(lambda:renderer_identity(r,TARGET))
        edits,evidence=prepare(p,stock,r)
        require(set(edits)=={etf.STOCK_CONFIG,etf.META}, "Unexpected ETF edits")
        derived=stock.derive(out/"etf-test.jar",edits)
        require(derived.sha==stock.derive(out/"second.jar",edits).sha and
                derived.archive.testzip() is None,"Bad output")
        for n in stock.names-set(edits):
            require(derived.read(n)==stock.read(n),"Unrelated ETF content changed")
        before,after=(json.loads(j.read(etf.STOCK_CONFIG)) for j in (stock,derived))
        before["client"].remove("MixinModelPart")
        require(before==after,"Unrelated stock mixins changed")
        require(evidence["overlay_callbacks"]==["renderEmissive","renderEnchanted"],
                "ETF overlay contract changed")
        print("Live cuboid writer and vanilla fallback anchored; only one stock ModelPart registration replaced",flush=True)

        inputs=[(p,stock),(next(p for p in PROFILES if p.key=="emf"),refs[entity.EMF_SHA])]
        generated_resources(out/"generated",TARGET,"2.6-dev",r,inputs)
        class Bridge:
            def read(self,n): return (out/"generated"/n).read_bytes()
        bridge=Bridge()
        cfg=json.loads(bridge.read(RENDERHOOKS))
        require(cfg["client"]==["emf.EmfShaderFormatGuard",*etf.HOOKS],"EMF coexistence changed")
        meta=tomllib.loads(bridge.read("META-INF/neoforge.mods.toml").decode())
        require({x["modId"] for x in meta["dependencies"][ID] if x["type"]=="required"}==
                {"minecraft","embeddium","entity_model_features","entity_texture_features"},
                "Wrong required dependencies")
        require(not (out/"generated"/(ID+".sspb.mixins.json")).exists(),"SSPB renderer hook reappeared")
        check_output(derived,p,edits,r,bridge)

        refusal(lambda:prepare(p,Jar.from_bytes(stock.path.name,stock.data+b"changed"),r))
        class MissingLowering:
            names=r.names
            manifest=r.manifest
            def getclass(self,name):
                if name==etf.EARLY: raise Refused("missing compile endpoint")
                return r.getclass(name)
        refusal(lambda:prepare(p,stock,MissingLowering()))
        class ConflictingLegacy(MissingLowering):
            names=r.names|{etf.LEGACY+".class"}
            getclass=r.getclass
        refusal(lambda:prepare(p,stock,ConflictingLegacy()))
        print("EMF+ETF generated together; stale layout, altered stock file and legacy renderer alias refused",flush=True)
        compile_harness(out,stock,mixinextras)
    require(all(digest(j.path.read_bytes())==sha for sha,j in refs.items()),"Fixture modified")


if __name__=="__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
