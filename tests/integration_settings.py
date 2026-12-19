#!/usr/bin/env python3
"""Run genuine archived Celeritas events/controls; no Minecraft bootstrap or network.
FCG classes are generated contract doubles, not a publisher JAR. CWB is compiled
against its real API; the runtime substitutes its OS-facing manager and config.
"""
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge import fast_options as fast, pack_hooks as pack
from celeritasbridge.classfile import require, Refused, ClassFile, check_links
from celeritasbridge.jars import Jar, ROOT
from celeritasbridge.profiles import CEL, TAU, BRIDGE, identify,prepare
from celeritasbridge.staging import generated_resources

POSITIVE = "17b94c2001f16cac149c496f41c9033f78acfe6f1a9a61ebbc44495fa7bcb75e"


def javac(dest,paths,cp=(),release=17):
    subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-proc:none",
                    "-source",str(release),"-target",str(release),"-Xlint:-options","-d",dest,"-cp",
                    os.pathsep.join(str(x) for x in cp),*paths],check=True)


def write(base,owner,code):
    f=base/(owner+".java")
    f.parent.mkdir(exist_ok=True,parents=True)
    f.write_text("package "+owner.rsplit("/",1)[0].replace("/",".")+";\n"+code,encoding="utf-8")


def doubles(base):
    write(base,"it/unimi/dsi/fastutil/objects/ObjectOpenHashSet", """
public class ObjectOpenHashSet<E> {
    java.util.HashMap<E,E> keys = new java.util.HashMap<>();
    public E addOrGet(E e) { return keys.computeIfAbsent(e, k -> k); }
}""")
    write(base,pack.CWB+"CWB","public final class CWB { public static final CWBConfig CONFIG=new CWBConfig(); }")
    write(base,pack.CWB+"CWBConfig","public class CWBConfig { public int saves; public void save(){saves++;} }")
    write(base,pack.CWB+"util/OS","public class OS { public static boolean isMacOS(){return false;} public static boolean isWindows(){return false;} }")
    write(base,pack.WINDOW,"""
public interface FullscreenManager {
    class Sim implements FullscreenManager {
        public int changes;
        public FullscreenMode value = FullscreenMode.OFF;
        public FullscreenMode getFullscreenMode(){return value;}
        public void setFullscreenMode(FullscreenMode m){value=m;changes++;}
    }
    Sim SINGLE = new Sim();
    static FullscreenManager getInstance(){return SINGLE;}
    FullscreenMode getFullscreenMode();
    void setFullscreenMode(FullscreenMode m);
}""")


def synthetic_fcg(src):
    write(src,fast.CFG,"""
public class ConfigSystem {
    public static int saves;
    public static java.util.Map<String,Object> values = new java.util.HashMap<>();
    public static boolean readBoolean(String key,boolean value){return (Boolean)values.getOrDefault(key,value);}
    public static long readLong(String key,long value){return ((Number)values.getOrDefault(key,value)).longValue();}
    public static String readString(String key,String value){return (String)values.getOrDefault(key,value);}
    public static void write(String key,Object value){values.put(key,value);}
    public static void saveToDisk(){saves++;}
}""")
    write(src,fast.THREADS,"public class ModuleEntryPoint { public static final int defaultParallelism = Integer.parseInt(\"2\"); }")
    write(src,fast.AUTO.split("$")[0],"public class Config { public enum AutoSaveMode { VANILLA, ENHANCED, PERIODIC } }")
    write(src,fast.CLIENT,"""
public class ClientSetup {
    public static void init() {
        if (!"embeddium".equals(System.getProperty("example"))) return;
        try { com.misanthropy.fastchunkgen.client.embeddium.EmbeddiumCompat.register(); }
        catch(Throwable ignored) {}
    }
}""")
    write(src,fast.UI+"EmbeddiumCompat", """
public class EmbeddiumCompat {
    public static void register() { Class<?> x=org.embeddedt.embeddium.api.OptionGUIConstructionEvent.class; }
}""")
    write(src,fast.LEGACY,"public class OptionGUIConstructionEvent {}")
    write(src,fast.UI+"OptionStore","""
public class OptionStore { public void save(){ com.misanthropy.fastchunkgen.base.common.config.ConfigSystem.saveToDisk(); } }""")
    write(src,fast.OLD+"OptionPage","public class OptionPage {}")
    write(src,fast.OLD+"OptionImpl","public class OptionImpl {}")
    write(src,"com/google/common/collect/ImmutableList","public class ImmutableList {}")
    write(src,fast.UI+"OptionFactory","""
import me.jellysquid.mods.sodium.client.gui.options.OptionImpl;
class OptionFactory {
    static final String FLAG="REQUIRES_GAME_RESTART";
    static void save(String key,Object v) { com.misanthropy.fastchunkgen.base.common.config.ConfigSystem.write(key,v); }
    static OptionImpl bool(String key,boolean initial){return null;}
    static OptionImpl slider(String key,long initial,int lo,int hi,int step,Object f){return null;}
    static OptionImpl sliderDisabledAtZero(String key,long initial,int hi,int step,Object f){return null;}
    static OptionImpl cycling(String key,Object a,Object b,String[] names){return null;}
}""")
    ops = []
    for section,key,kind,fallback,lo,hi,step,caption in fast.schema().values():
        if kind=="bool":
            args={"cpu2":"parallel>=2","cpu3":"parallel>=3"}.get(fallback,fallback)
        elif kind=="cycling":
            args='null,null,new String[]{"VANILLA","ENHANCED","PERIODIC"}'
        else:
            d="parallel" if fallback=="cpu" else fallback+"L"
            args=",".join([d]+([] if kind=="sliderDisabledAtZero" else [lo])+[hi,step,"null"])
        ops.append('OptionFactory.'+kind+'("'+key+'",'+args+');')
    write(src,fast.PAGE,"""
import com.google.common.collect.ImmutableList;
public class FastChunkGenPage extends me.jellysquid.mods.sodium.client.gui.options.OptionPage {
    private static ImmutableList build() {
        int parallel=Math.max(1,com.misanthropy.fastchunkgen.base.ModuleEntryPoint.defaultParallelism);
        """+"\n".join(ops)+"""
        return null;
    }
}""")


def stock(tmp,classes,version="0.50",rewrite=None):
    p=tmp/"synthetic.jar"
    with ZipFile(p,"w") as z:
        z.writestr("META-INF/mods.toml",'[[mods]]\nmodId="fastchunkgen"\nversion="'+version+'"\n')
        for f in (classes/fast.BASE).rglob("*.class"):
            name=f.relative_to(classes).as_posix()
            z.writestr(name,(rewrite or {}).get(name,f.read_bytes()))
    return Jar(p)


def reject(fn):
    try:fn()
    except Refused:return
    raise AssertionError("Unsafe input accepted")


def run(renderer,cwb):
    r,a = Jar(renderer),Jar(cwb)
    require(r.sha==POSITIVE,"Historical renderer mismatch")
    node="1.21.1-neoforge"
    p=identify(a,node)
    edits,proof=prepare(p,a,r)
    require(not edits and proof["mode_count"]==4,"CWB not retained intact")
    with TemporaryDirectory() as d:
        tmp=Path(d)
        doubles(tmp/"runtime")
        synthetic_fcg(tmp/"contracts")
        fc=tmp/"fc"
        javac(fc,list((tmp/"contracts").rglob("*.java")))
        bad=stock(tmp,fc,"0.51")
        reject(lambda:fast.inspect(bad))
        changed,_=bad.getclass(fast.PAGE).remap({"ioSystem.async":"ioSystem.unknown"})
        reject(lambda:fast.inspect(stock(tmp,fc,rewrite={fast.PAGE+".class":changed.data})))
        stock38=stock(tmp,fc,"0.38")
        require(len(fast.inspect(stock38)[1])==35,"Synthetic schema mismatch")
        stock50=stock(tmp,fc)
        reject(lambda:fast.local_profile(stock50,"1.21.1-neoforge",stock50.sha))
        reject(lambda:fast.local_profile(stock50,fast.TARGET,"0"*64))
        spec,rows=fast.local_profile(stock50,fast.TARGET,stock50.sha)
        edits,proof=fast.plan(spec,stock50,r)
        require(not edits and proof["recognized_settings"]==35,"Unexpected FastChunkGen result")
        generated_resources(tmp/"generated",fast.TARGET,"2.6.0-dev",r,[(spec,stock50)])
        generated_resources(tmp/"neoforge",node,"2.6.0-dev",r,[(p,a)])
        meta=tomllib.loads((tmp/"neoforge/META-INF/neoforge.mods.toml").read_text())
        require(any(dep["modId"]=="cwb" for dep in meta["dependencies"]["celeritasbridge"]),"Missing CWB dependency")
        # Compile against the actual archived renderer and the stock CWB binary first,
        # then load replacement window/config endpoints in a separate classpath.
        out=tmp/"adapters"
        javac(out,[f for addon in ("fastchunkgen","cwb") for f in
                   (ROOT/"adapters"/addon/"java").rglob("*.java")],[renderer,cwb,stock50.path])
        counts={"renderer":set(),"cwb":set(),"fcg(double)":set()}
        for f in out.rglob("*.class"):
            c=ClassFile(f.read_bytes())
            require(c.major==61,"Wrong Java 17 output")
            for label,j,prefix in (("renderer",r,(CEL,TAU)),("cwb",a,(pack.CWB,)),("fcg(double)",stock50,(fast.BASE,))):
                counts[label].update(check_links(c,j.getclass,prefix))
        print("Linked unique symbols:",{k:len(v) for k,v in counts.items()},flush=True)
        sim=tmp/"sim"
        javac(sim,[*(tmp/"runtime").rglob("*.java"),ROOT/"tests/settings/ControlTest.java"],
              [out,renderer,cwb,stock50.path])
        cp=os.pathsep.join(str(x) for x in (sim,out,tmp/"generated",renderer,cwb,stock50.path))
        subprocess.run(["java","-Xverify:all","-cp",cp,"harness.ControlTest"],check=True)


if __name__=="__main__": run(*map(Path,sys.argv[1:]))
