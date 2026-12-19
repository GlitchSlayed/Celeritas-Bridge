#!/usr/bin/env python3
"""Contract tests only. No actual Fabric binary, game launch, or Mixin application.
Use copies of parsed historical symbol tables to exercise alternate namespaces; the
release identify() path is intentionally never satisfied by these test doubles.
"""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge import entity_hooks as e,modern_hooks as m
from celeritasbridge.jars import ROOT, TARGETS, Jar, ID, VERSION
from celeritasbridge.classfile import require, ClassFile
from celeritasbridge.profiles import PROFILES,BRIDGE,identify,renderer_identity
from celeritasbridge.staging import generated_resources,RENDERHOOKS
from integration_settings import POSITIVE, reject, write, javac


def entrypoints(tmp):
    src = tmp/"src"
    write(src,"net/fabricmc/api/ClientModInitializer","public interface ClientModInitializer { void onInitializeClient(); }")
    write(src,"net/minecraftforge/fml/common/Mod","public @interface Mod {String value();}")
    write(src,"net/neoforged/api/distmarker/Dist","public enum Dist {CLIENT}")
    write(src,"net/neoforged/fml/common/Mod","public @interface Mod {String value(); net.neoforged.api.distmarker.Dist[] dist();}")
    for target,spec in TARGETS.items():
        out=tmp/target/"entry"
        loader=target.split("-")[1]
        files=[*(src.rglob("*.java")),*(ROOT/"client/src/main/java").rglob("*.java"),
               *(ROOT/"platform"/loader/"java").rglob("*.java")]
        javac(out,files,release=spec["java"])
        emitted=[ClassFile(f.read_bytes()) for f in (out/BRIDGE).glob("*.class")]
        require(len(emitted)==2 and all(c.major==44+spec["java"] for c in emitted),"Wrong entrypoint bytecode")
    print("Six platform entrypoints + shared Guard compile with loader doubles at target bytecode 8/17/21")


def verify(fixtures,archived):
    r=Jar(next(archived.glob("celeritas* (1).jar")))
    require(r.sha==POSITIVE,"Historical fixture drift")
    emf=Jar(next(fixtures.glob("entity_model_features*.jar")))
    cwb=Jar(next(fixtures.glob("cwb-*.jar")))
    require(identify(emf,"1.21.1-neoforge").sha==e.EMF_SHA,"Wrong real EMF fixture")
    mapping={e.CONSUMER:"net/minecraft/class_4588","com/mojang/blaze3d/vertex/DefaultVertexFormat":"net/minecraft/class_290",
             "com/mojang/blaze3d/vertex/VertexFormat;":"net/minecraft/class_293;","f_85812_":"field_1580"}
    class MockRenderer:
        sha=r.sha
        def getclass(self,name):
            c=r.getclass(name)
            if name in (e.WRITER,e.MODEL_VERTEX):return c.remap(mapping)[0]
            return c
    class MockAddon:
        sha=emf.sha
        def unsigned(self):pass
        def metadata(self,loader):
            return {},{"id":"entity_model_features","version":"3.3.16","depends":{"minecraft":"*"}}
        def getclass(self,name):
            c=emf.getclass(name)
            return c.remap(mapping)[0] if name==e.EMF_WRITE+"$Bridge" else c

    with TemporaryDirectory() as d:
        tmp=Path(d)
        entrypoints(tmp)
        snapshots=json.loads((ROOT/"docs/pack-snapshots.json").read_text())
        for target in ("1.20.1-fabric","1.21.1-fabric"):
            node=MockRenderer()
            node.manifest={"Stonecutter-Node-Project":target,"Stonecutter-Node-Version":target.split("-")[0]}
            entries = [x for x in PROFILES if x.target==target]
            require({p.key for p in entries}=={"cwb","emf"},"Wrong Fabric set")
            source=next(s for s in snapshots if s["target"]==target and s["name"]=="Additive")
            pins={lead.get("sha512") for lead in source["leads"]}
            require(all(p.sha in pins and len(p.sha)==128 for p in entries),"SHA-512 mismatched")
            for j in (emf,cwb):reject(lambda:identify(j,target))
            reject(lambda:renderer_identity(r,target))
            edits,info=e.fabric_plan(MockAddon(),node,target)
            require(info["layout"]==e.CEL_LAYOUT and info["namespace"]=="Fabric intermediary",
                    "Bad layout")
            require(json.loads(edits["fabric.mod.json"])["depends"][ID]=="="+VERSION,"Missing Fabric bridge lock")
            require(len(edits)==2,"Excessive Fabric edits")
            class BadMapping(MockRenderer):
                manifest=node.manifest
                def getclass(self,name):
                    if name==e.MODEL_VERTEX:return r.getclass(name)
                    return super().getclass(name)
            reject(lambda:e.fabric_plan(MockAddon(),BadMapping(),target))
            inputs=[(p,cwb if p.key=="cwb" else MockAddon()) for p in entries]
            out=tmp/target/"resources"
            generated_resources(out,target,"2.6-dev",node,inputs)
            metadata=json.loads((out/"fabric.mod.json").read_text())
            cfg=json.loads((out/RENDERHOOKS).read_text())
            require(set(metadata["depends"])>={"minecraft","fabricloader","embeddium","entity_model_features","cwb"},
                    "Missing required Fabric inputs")
            require(metadata["mixins"]==[{"config":RENDERHOOKS,"environment":"client"}] and
                    cfg["client"]==m.GENERATED["emf"] and cfg["compatibilityLevel"]=="JAVA_"+str(TARGETS[target]["java"]),
                    "Wrong Fabric Mixin configuration")
            print(target,"mapped doubles: two pinned inputs, writer/format/shader gate, correct metadata, cross-loader refusal")


if __name__=="__main__":verify(*(Path(x).resolve() for x in sys.argv[1:]))
