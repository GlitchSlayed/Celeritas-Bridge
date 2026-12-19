#!/usr/bin/env python3
"""Exact stock mod, historical renderer linkage and generated resource checks. No Minecraft launch."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import tomllib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge import modern_hooks as m
from celeritasbridge.classfile import Refused,require
from celeritasbridge.jars import Jar,ROOT,digest,ID,VERSION
from celeritasbridge.profiles import PROFILES,prepare,renderer_identity
from celeritasbridge.staging import generated_resources,RENDERHOOKS,check_output
from celeritasbridge.wheels import TARGET,require_inputs

REF="17b94c2001f16cac149c496f41c9033f78acfe6f1a9a61ebbc44495fa7bcb75e"


def reject(fn):
    try:
        fn()
    except Refused:
        return
    raise AssertionError("Expected refusal")


def verify(folder,ref_folder):
    r = next(j for f in ref_folder.glob("celeritas*.jar") if (j:=Jar(f)).sha==REF)
    reject(lambda:renderer_identity(r,"1.20.1-forge"))
    inputs = [(p, next(j for f in folder.glob(p.key+"*.jar") if (j:=Jar(f)).sha==p.sha))
              for p in PROFILES if p.key in m.CONFIGS]
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        generated_resources(d/"generated",TARGET,"2.6.0-dev",r,inputs)
        cfg = json.loads((d/"generated"/RENDERHOOKS).read_text())
        meta = tomllib.loads((d/"generated"/"META-INF/neoforge.mods.toml").read_text())
        require(cfg["client"] == m.hooks([p.key for p,_ in inputs]) and
                meta["mixins"]==[{"config":RENDERHOOKS}], "Incorrect companion metadata")
        require(set(d["modId"] for d in meta["dependencies"][ID] if d["type"]=="required") ==
                {"minecraft","embeddium",*(p.mod for p,_ in inputs)}, "Wrong dependencies")
        class Bridge:
            def read(self,name):
                return (d/"generated"/name).read_bytes()
        bridge=Bridge()
        for p,jar in inputs:
            base,package,scope,old = m.CONFIGS[p.key]
            changed, evidence=prepare(p,jar,r)
            require(set(changed)=={base,"META-INF/neoforge.mods.toml"}, "Unexpected stock edit")
            out=jar.derive(d/(p.key+"-derived.jar"),changed)
            require(not out.archive.testzip(),"Bad derivative")
            require(out.sha==jar.derive(d/(p.key+"-again.jar"),changed).sha,"Nonreproducible derivative")
            original,new = (json.loads(a.read(base)) for a in (jar,out))
            require(original[scope]==[x for x in original[scope] if x in old or x in new[scope]],"Lost stock hooks")
            require(new=={**original,scope:[x for x in original[scope] if x not in old]},"Mixin config overreach")
            before,after=(a.metadata("neoforge")[1] for a in (jar,out))
            mine=after["dependencies"][p.mod][-1]
            require(mine=={"modId":ID,"type":"required","versionRange":f"[{VERSION}]",
                           "ordering":"NONE","side":"CLIENT"}, "Wrong companion requirement")
            after["dependencies"][p.mod].pop()
            require(before==after,"Unrelated dependency or metadata changed")
            check_output(out,p,changed,r,bridge)
            for name in jar.names-set(changed):
                require(out.read(name)==jar.read(name),"Unrelated bytes changed: "+name)
            reject(lambda:prepare(p,Jar.from_bytes(jar.path.name,jar.data+b"repacked"),r))
            for expected in m.GENERATED[p.key]:
                java = ROOT/"adapters/renderhooks/java/dev/glitchslayed/celeritasbridge/renderhooks"/(expected.replace(".","/")+".java")
                code = java.read_text()
                require("remap = false" in code and re.search(r"require = 1, allow = 1",code),
                        "Source injector no longer requires exactly one target")
            require(digest(jar.path.read_bytes())==p.sha,"Original was modified")
            print(p.mod,p.version,": exact cfg migration;",len(old),"stock renderer hooks replaced,",
                  len(evidence["renderer_hooks"]),"bridge hooks, unrelated entries unchanged")

        # Native wheel and addon hooks may live in the same generated companion.
        local = d/"selected"
        local.mkdir()
        for prefix in ("create","colorwheel","copycats","moreculling","fwa"):
            src = next(folder.glob(prefix+"*.jar"))
            (local/src.name).write_bytes(src.read_bytes())
        wheel = require_inputs(TARGET,local,inputs)
        generated_resources(d/"combined",TARGET,"2.6.0-dev",r,inputs,wheel)
        assert set(json.loads((d/"combined"/RENDERHOOKS).read_text())["client"])==set(cfg["client"])
        assert (d/"combined"/(ID+".native-wheels")).is_file()
        assert not (d/"combined"/(ID+".sspb.mixins.json")).exists()
        print("All three profiles coexist with the wheel handoff; SSPB renderer lighting remains absent")

        class NoAnchors:
            def getclass(self,owner):
                if owner in {m.OCCLUSION,m.RENDERER}:
                    raise Refused("Deliberately missing anchor")
                return r.getclass(owner)
        for p,jar in inputs:
            reject(lambda:prepare(p,jar,NoAnchors()))
        print("Missing renderer anchors and repacked addon fixtures refused")


if __name__=="__main__":
    verify(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
