#!/usr/bin/env python3
"""Regression: two sets of real NeoForge add-ons plus an isolated historical renderer.
No game class is loaded during plan generation. The hand/Seamless harness uses doubles.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge import pack_hooks as ph,wheels as wh,entity_hooks as entity,etf_hook as etf
from celeritasbridge.classfile import ClassFile, require, check_links
from celeritasbridge.jars import Jar, ROOT, ID, digest
from celeritasbridge.profiles import identify,prepare,PROFILES,CEL,TAU,BRIDGE
from celeritasbridge.staging import generated_resources,check_output,RENDERHOOKS,build
from integration_settings import javac,write,reject,POSITIVE
import etf_regression

def candidate(j):return identify(j,wh.TARGET),j


def verify(folder,prior,core,addons):
    def get(base,pattern):
        matches=list(base.glob(pattern+"*.jar"))
        require(len(matches)==1,"Missing or ambiguous fixture "+pattern)
        return Jar(matches[0])
    render=get(core,"celeritas* (1)")
    require(render.sha==POSITIVE,"Wrong renderer")
    create=get(folder,"create-")
    mech=get(folder,"mechanicals-")
    van=get(folder,"vanillin-")
    bits=get(folder,"bits_n_tracks-")
    terrain=get(folder,"terrain_slabs-")
    color=get(addons,"colorwheel-")
    copycats=get(folder,"copycats-")
    iris=get(folder,"iris-")
    seamless=get(prior,"seamless-")
    etf_old=get(prior,"entity_texture_features-")
    remi=[get(x,"remi-") for x in (folder,prior)]
    snapshots=json.loads((ROOT/"docs/pack-snapshots.json").read_text())
    atm=next(x for x in snapshots if x["local"]=="atm10.json")
    for key,j in (("create",create),("copycats",copycats),("iris",iris),("colorwheel",color),
                  ("immediatelyfast",get(addons,"ImmediatelyFast-")),("modernfix",get(addons,"modernfix-"))):
        sha1=hashlib.sha1(j.data).hexdigest()
        require(any(x["project"]==key and x["sha1"]==sha1 for x in atm["leads"]),"ATM10 fingerprint drift: "+key)
    print("ATM10: six matching JAR fingerprints (Create, Copycats+, Iris, Colorwheel, ImmediatelyFast, ModernFix); not a renderer combination")
    require(ph.validate_page(color,ph.OLD)==ph.validate_page(render)==32,"Page contract mismatch")
    require(ph.hand_layout(iris)=="stock-split" and ph.hand_layout(render)=="bitspose","Hand detection drift")
    inputs=[candidate(j) for j in (bits,terrain,seamless,etf_old,remi[0])]
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        inside=root/"input"
        inside.mkdir()
        def add(j):
            dest=inside/j.path.name
            dest.write_bytes(j.data)
            return dest
        add(create)
        add(mech)
        pair=wh.require_inputs(wh.TARGET,inside)
        require(pair.flywheel.sha==wh.FLYWHEEL and len(pair.hosts)==2,"Duplicate 1.0.6 not coalesced")
        add(van)
        add(color)
        add(bits)
        reject(lambda:wh.require_inputs(wh.TARGET,inside))
        selected=wh.require_inputs(wh.TARGET,inside,inputs)
        require(set(selected.hosts)=={"create","mechanicals","vanillin"} and
                selected.flywheel.sha==wh.FLYWHEEL_107,"Unresolved Vanillin lower bound")
        evidence,binding=wh.verify_backend(render,selected,"forge")
        require(evidence["event_binding"]=="native-remapper" and evidence["checked_backend_members"]==14,
                "Unexpected renderer route")
        for route in ("native-remapper","direct-binding"):
            dest=root/route
            dest.mkdir()
            log={**evidence,"event_binding":route}
            wh.stage_wheels(selected,dest,log,binding,render,"forge")
            require(len(log["outputs"])==3,"Duplicated Flywheel provider or external Colorwheel")
            for owner,(v,stock) in selected.hosts.items():
                result=Jar(next(dest.glob(owner+"*.jar")))
                path=wh.HOSTS[stock.sha][2]
                allowed={wh.ANIM+".class",wh.ANIM+"$Internals.class"} if owner=="vanillin" else set()
                if route=="direct-binding":allowed.add(path)
                require(result.names==stock.names and result.archive.testzip() is None,"Corrupt host")
                require({k for k in result.names if stock.read(k)!=result.read(k)}==allowed,"Unexpected edit")
                if not allowed:require(result.sha==stock.sha,"Unneeded repack")
                nested=Jar.from_bytes(path,result.read(path))
                if route=="direct-binding":
                    require(nested.read(wh.HOOK+".class")==binding.data,"One nested provider was missed")
                if owner=="vanillin":
                    gate=result.getclass(wh.ANIM)
                    require(b"embeddium" in gate.pool and b"sodium" not in gate.pool,"Vanillin gate")
                    inner=result.getclass(wh.ANIM+"$Internals")
                    require(len(check_links(inner,render.getclass,(CEL,)))==2,"Vanillin SpriteUtil")
        from unittest.mock import patch
        with patch("celeritasbridge.staging.command") as cmd:
            reject(lambda:build(wh.TARGET,[bits.path],root/"blocked",inside))
            cmd.assert_not_called()
        extra=inside/"also-create.jar"
        extra.write_bytes(create.data)
        reject(lambda:wh.require_inputs(wh.TARGET,inside,inputs))
        extra.write_bytes(pair.flywheel.data)
        reject(lambda:wh.require_inputs(wh.TARGET,inside,inputs))
        extra.write_bytes(van.data+b"edited")
        reject(lambda:wh.require_inputs(wh.TARGET,inside,inputs))
        with TemporaryDirectory() as sub:
            suspect=Path(sub)
            for jar in (create,bits,get(folder,"sable-neo")):
                (suspect/jar.path.name).write_bytes(jar.data)
            report,_=wh.preflight(wh.TARGET,suspect,inputs)
            require(any("!META-INF/" in message and "veil" in message and "renderer conflict" in message
                        for message in report["blockers"]),"Missed bundled Veil")
        print("Bits: incomplete dependency folder refused before Git; real Sable embeds conflicting Veil")
        print("3 exact hosts; 1.0.6 and 1.0.7-49 checked; native and simulated direct route; duplicates refused")
        resources=root/"resources"
        generated_resources(resources,wh.TARGET,"2.6.0-dev",render,inputs,selected)
        cfg=json.loads((resources/RENDERHOOKS).read_text())
        require("bitspose.BitsHand" in cfg["client"] and "bitsmatrix.BitsHand" not in cfg["client"],"Mixed stages")
        meta=tomllib.loads((resources/ph.META).read_text())
        deps={x["modId"]:x["versionRange"] for x in meta["dependencies"][ID] if x["type"]=="required"}
        require(deps["flywheel"]=="[1.0.7-49]" and set(deps)>={"create","mechanicals","vanillin","seamless"},
                "Wrong host dependencies")
        class Companion:
            def read(self,n):return (resources/n).read_bytes()
            def getclass(self,n):raise AssertionError("Unexpected bridge linkage "+n)
        for p,stock in inputs:
            edits,info=prepare(p,stock,render)
            reject(lambda:prepare(p,Jar.from_bytes(stock.path.name,stock.data+b"changed"),render))
            if p.key=="remi":
                require(not edits and info["stock_archive"],"Native sprite alias was ignored")
                continue
            result=stock.derive(root/(p.key+".jar"),edits)
            require(result.archive.testzip() is None and
                    result.sha==stock.derive(root/(p.key+"-2.jar"),edits).sha,"Nondeterministic output")
            require({n for n in stock.names if stock.read(n)!=result.read(n)}==set(edits),"Unexpected changes")
            check_output(result,p,edits,render,Companion())
            if p.key=="bits":
                fixed=result.getclass(ph.BITS_HOOK)
                require((ph.NATIVE+ph.PAGE).replace("/",".").encode() in fixed.pool,"Still targeting external Colorwheel")
                require(stock.read(ph.SPLIT_HOOK+".class")==result.read(ph.SPLIT_HOOK+".class"),"Split-tool hook changed")
            if p.key=="terrain":
                require(("L"+ph.RENDERER+";").encode() in result.getclass(ph.OFFSET).pool,"Wrong block renderer")
            if p.key=="seamless":
                cfg=json.loads(stock.read(ph.SEAM_CONFIG))
                cfg["mixins"].remove("SodiumGameOptionPagesMixin")
                require(cfg==json.loads(result.read(ph.SEAM_CONFIG)),"Other Seamless hooks changed")
        class MissingAlias:
            names=render.names-{ph.LEGACY_SPRITE+".class"}
            getclass=render.getclass
        for addon in remi:
            p,_=candidate(addon)
            require(prepare(p,addon,render)[0]=={},"Unexpected native fallback rewrite")
            edits,_=prepare(p,addon,MissingAlias())
            require(set(edits)=={ph.REMI+".class",ph.META},"Unexpected REMI edits")
            require(ph.NATIVE_SPRITE.replace("/",".").encode() in ClassFile(edits[ph.REMI+".class"]).pool,
                    "Lookup not repaired")
        print("Terrain, Bits, Seamless, ETF 7.2.8: exact edits only; REMI 4.9.0+4.9.2 native + simulated missing alias")
        class Drift:
            def getclass(self,name):
                from copy import copy
                cls=copy(render.getclass(name))
                if name==ph.NATIVE+ph.PAGE:
                    key=("takeFrom","(L"+name+";)V")
                    flags,code=cls.methods[key]
                    cls.methods={**cls.methods,key:(flags,code[:-1]+b"\0")}
                return cls
        reject(lambda:ph.validate_page(Drift()))
        reject(lambda:identify(get(prior,"bits_n_tracks-"),wh.TARGET))
        reject(lambda:identify(get(prior,"entity_model_features-"),wh.TARGET))
        render_harness(root,render,bits,seamless,core/"mextras.jar")
        etf_regression.compile_harness(root/"prior-overlay",etf_old,core/"mextras.jar")
        require(all(digest(j.path.read_bytes())==j.sha for j in (create,mech,van,color,bits,terrain,seamless,etf_old,*remi)),
                "Original fixture changed")


def render_harness(root,renderer,bits,seamless,extras):
    src=root/"types"
    write(src,"org/spongepowered/asm/mixin/Mixin","public @interface Mixin { Class<?>[] value(); boolean remap(); }")
    write(src,"net/neoforged/api/distmarker/Dist","public enum Dist { CLIENT, DEDICATED_SERVER }")
    write(src,"net/minecraft/client/Camera","public class Camera {}")
    write(src,"net/minecraft/client/renderer/GameRenderer","public class GameRenderer {}")
    write(src,"com/mojang/blaze3d/vertex/PoseStack","public class PoseStack {}")
    write(src,"org/joml/Matrix4fc","public interface Matrix4fc {}")
    write(src,"net/minecraft/client/OptionInstance","""public class OptionInstance<T>{
        T value; public OptionInstance(T v){value=v;} public void set(T v){value=v;} public T get(){return value;}
    }""")
    write(src,"net/minecraft/client/Options","public class Options { public int saved; public void save(){saved++;} }")
    write(src,"net/minecraft/client/Minecraft","""public class Minecraft{
        static final Minecraft GAME=new Minecraft(); public static Minecraft getInstance(){return GAME;}
        public final Options options=new Options();
    }""")
    write(src,"net/minecraft/network/chat/Component","public interface Component {String getString();}")
    write(src,"it/unimi/dsi/fastutil/objects/ObjectOpenHashSet","""public class ObjectOpenHashSet<T>{
        java.util.Map<T,T> map=new java.util.HashMap<>(); public T addOrGet(T t){return map.computeIfAbsent(t,x->x);}
    }""")
    write(src,"net/neoforged/neoforge/client/event/RenderFrameEvent","public class RenderFrameEvent { public static class Pre {} }")
    compile_out=root/"classes"
    files=[*src.rglob("*.java")]
    for name in ("bitspose","bitsmatrix"):
        files.append(ROOT/("adapters/renderhooks/java/"+BRIDGE+"renderhooks/"+name+"/BitsHand.java"))
    files.extend((ROOT/"adapters/seamless").rglob("*.java"))
    cp=[renderer.path,bits.path,seamless.path,extras]
    javac(compile_out,files,cp,release=21)
    for file in (compile_out/BRIDGE).rglob("*.class"):
        c=ClassFile(file.read_bytes())
        check_links(c,renderer.getclass,(ph.IRIS,CEL,TAU))
        check_links(c,bits.getclass,(ph.BITS,))
        check_links(c,seamless.getclass,(ph.SEAM,))
    runtime=root/"fixture"
    write(runtime,ph.SEAMLESS,"""public class Seamless {
        public static java.util.Set<String> modIds=new java.util.HashSet<>();
        public static net.minecraft.client.OptionInstance<Boolean> fastOption=new net.minecraft.client.OptionInstance<>(false);
        public static final net.minecraft.network.chat.Component FAST_SEAMLESS_TEXT=()->"Fast Seamless";
        public static final net.minecraft.network.chat.Component FAST_SEAMLESS_TOOLTIP=()->"Outline behavior";
    }""")
    # Load the pass holder directly, not a full mod bootstrap. No renderer nor mixin weaving.
    javac(compile_out,[*runtime.rglob("*.java"),ROOT/"tests/settings/HandTest.java"],[compile_out,*cp],release=21)
    subprocess.run(["java","-Xverify:all","-cp",os.pathsep.join(str(x) for x in (compile_out,*cp)),
                    "harness.HandTest"],check=True)


if __name__=="__main__":verify(*(Path(x).resolve() for x in sys.argv[1:]))
