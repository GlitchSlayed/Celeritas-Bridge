#!/usr/bin/env python3
"""Static real-byte checks, not a client launch or NeoForge Java compilation."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tomllib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge import cap_hook as cap, entity_hooks as entity
from celeritasbridge.classfile import Refused,require
from celeritasbridge.jars import Jar, ID, VERSION,digest
from celeritasbridge.profiles import PROFILES,prepare,renderer_identity
from celeritasbridge.staging import generated_resources,RENDERHOOKS,check_output
from celeritasbridge.wheels import TARGET

REF="17b94c2001f16cac149c496f41c9033f78acfe6f1a9a61ebbc44495fa7bcb75e"


def refuse(fn):
    try:
        fn()
    except Refused:
        return
    raise AssertionError("Expected refusal")


def verify(folders):
    wanted={REF,entity.EMF_SHA,entity.ETF_SHA,cap.SHA}
    fixtures={}
    for folder in folders:
        for f in folder.glob("*.jar"):
            if not f.is_file() or f.stat().st_size>10**7: continue
            sha=digest(f.read_bytes())
            if sha in wanted: fixtures[sha]=Jar(f)
    require(fixtures.keys()==wanted,"Missing exact stock regression fixture(s)")
    renderer=fixtures[REF]
    refuse(lambda:renderer_identity(renderer,"1.20.1-forge"))
    inputs=[(p,fixtures[p.sha]) for p in PROFILES if p.target==TARGET and p.key in {"emf","fpscap"}]
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        generated_resources(root/"companion",TARGET,"2.6-dev",renderer,inputs)
        class Bridge:
            def read(self,name):
                return (root/"companion"/name).read_bytes()
            def getclass(self,owner):
                raise AssertionError("Unexpected class link in a stock derivative: "+owner)
        bridge=Bridge()
        cfg=json.loads(bridge.read(RENDERHOOKS))
        expected=["emf.EmfShaderFormatGuard","fpscap.NativeFpsOption"]
        require(cfg["required"] and cfg["client"]==expected,"Wrong native mixin set")
        deps=tomllib.loads(bridge.read("META-INF/neoforge.mods.toml").decode())["dependencies"][ID]
        require({d["modId"] for d in deps if d["type"]=="required"}==
                {p.mod for p,_ in inputs}|{"minecraft","embeddium"},"Wrong client dependencies")
        for p,jar in inputs:
            changes,notes=prepare(p,jar,renderer)
            output=jar.derive(root/(p.key+".jar"),changes)
            require(output.sha==jar.derive(root/(p.key+"-again.jar"),changes).sha,"Derivative drift")
            require(output.archive.testzip() is None,"Corrupt derivative")
            check_output(output,p,changes,renderer,bridge)
            for entry in jar.names-set(changes):
                require(output.read(entry)==jar.read(entry),"Unrelated entry changed")
            refuse(lambda:prepare(p,Jar.from_bytes(jar.path.name,jar.data+b"repacked"),renderer))
            if p.key=="emf":
                owner=entity.EMF_WRITE+"$Bridge"
                before=jar.getclass(owner); after=output.getclass(owner)
                require(before.data[before.tail:]==after.data[after.tail:],"Changed JVM instructions")
                require(entity.MODEL_VERTEX.replace("/",".").encode() in after.pool,"Wrong format name")
                require(notes["layout"]==entity.CEL_LAYOUT,"Wrong entity layout")
                class LayoutDrift:
                    manifest=renderer.manifest
                    def getclass(self, name):
                        if name!=entity.MODEL_VERTEX:
                            return renderer.getclass(name)
                        # Inject a wrong offset into the parsed view only, keeping the real stock archives intact.
                        from copy import copy
                        cls=copy(renderer.getclass(name))
                        cls.integer_constants=dict(cls.integer_constants)
                        cls.integer_constants["OFFSET_TEXTURE","I"]=17
                        return cls
                refuse(lambda:prepare(p,jar,LayoutDrift()))
                print("EMF 3.3.16: seven layout witnesses, two reflective constants replaced; code unchanged; layout drift refused")
            else:
                require(set(changes)=={cap.META},"Stock FPS implementations modified")
                require(notes["range"]==[10,1_000_000] and notes["stock_limiter_cutoff"]==1_000_001,
                        "Treating an internal cutoff as a legal saved option")
                print("FPS Cap Fix 1.0.37: exact MAX_FRAMERATE row, stock range/parser/limiter and mixin bytes preserved")
        require(not entity.etf_renderer_entry(renderer),"ETF historical call graph unexpectedly changed")
        require(fixtures[entity.ETF_SHA].metadata("neoforge")[0]["entity_texture_features"][1]=="7.2.9",
                "Wrong ETF negative fixture")
        print("ETF's legacy target is not called by the archived fast-render model mixin. The separate ETF regression checks the actual route.")
    require(all(digest(j.path.read_bytes())==sha for sha,j in fixtures.items()),"Fixture changed")
    print("No loader, GPU, current upstream compile or interactive UI validation")


if __name__=="__main__":
    verify([Path(d).resolve() for d in sys.argv[1:]])
