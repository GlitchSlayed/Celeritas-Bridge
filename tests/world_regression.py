#!/usr/bin/env python3
"""Two exact stock NeoForge inputs. A historical renderer is an ABI reference, not a deployment target."""
import json,os,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge import world_hooks as w,modern_hooks as m
from celeritasbridge.classfile import require,ClassFile,check_links
from celeritasbridge.jars import Jar,ROOT,digest
from celeritasbridge.profiles import identify,prepare,CEL,TAU,BRIDGE
from celeritasbridge.staging import generated_resources,check_output,RENDERHOOKS
from celeritasbridge.wheels import TARGET
from integration_settings import javac,write,POSITIVE,reject


def verify(fixtures,core):
    r=Jar(next(core.glob("celeritas* (1).jar")))
    require(r.sha==POSITIVE,"Wrong archived reference")
    jars={key:Jar(next(fixtures.glob(key+"-*.jar"))) for key in w.CONFIGS}
    inputs=[(identify(j,TARGET),j) for j in jars.values()]
    class Drift:
        manifest=r.manifest
        names=r.names
        def getclass(self,name):
            c=copy(r.getclass(name))
            c.local_ranges={}
            return c
    with TemporaryDirectory() as d:
        root=Path(d)
        gen=root/"generated"
        generated_resources(gen,TARGET,"2.6-dev",r,inputs)
        class Bridge:
            def read(self,path):return (gen/path).read_bytes()
        require(json.loads((gen/RENDERHOOKS).read_text())["client"]==m.hooks(w.CONFIGS),"Hook mismatch")
        for p,j in inputs:
            reject(lambda:prepare(p,j,Drift()))
            reject(lambda:prepare(p,Jar.from_bytes(j.path.name,j.data+b"repack"),r))
            edits,info=prepare(p,j,r)
            cfg,_,name=w.CONFIGS[p.key]
            require(set(edits)=={cfg,"META-INF/neoforge.mods.toml"},"Unexpected class or config edit")
            want=json.loads(j.read(cfg))
            want["client"].remove(name)
            require(json.loads(edits[cfg])==want and info["retired_hook"]==name,"Other hooks changed")
            out=j.derive(root/(p.key+".jar"),edits)
            require(j.names==out.names and out.archive.testzip() is None,"Invalid derivative")
            require(out.sha==j.derive(root/(p.key+"-again.jar"),edits).sha,"Nondeterministic copy")
            check_output(out,p,edits,r,Bridge())
            require(digest(j.path.read_bytes())==p.sha,"Original changed")
        print("Polytone + Supplementaries: actual stock classes untouched, one config hook replaced each; missing local table and repacks refused")
        harness(root,r,jars,core/"mextras.jar")


def harness(root,r,jars,extras):
    # Compile against actual add-on and renderer classes. Minecraft and Mixin annotation
    # types are local doubles. This does not bootstrap Moonlight or apply any mixins.
    src=root/"api"
    dest=root/"classes"
    mixin="org/spongepowered/asm/mixin/"
    write(src,mixin+"Mixin","public @interface Mixin { Class<?>[] value(); boolean remap(); }")
    for ann in ("Shadow","Final"):write(src,mixin+ann,"public @interface "+ann+" {}")
    write(src,mixin+"injection/At","""public @interface At {
        enum Shift { BEFORE,AFTER,NONE }
        String value(); String target(); boolean remap(); Shift shift() default Shift.NONE;
    }""")
    for ann in ("Slice","Constant"):write(src,mixin+"injection/"+ann,"public @interface "+ann+" {}")
    for ann in ("Inject","ModifyArg"):
        write(src,mixin+"injection/"+ann,"public @interface "+ann+
              "{ String[] method(); At at(); boolean remap(); int require(); int allow(); int index() default -1; }")
    write(src,mixin+"injection/callback/CallbackInfo","public class CallbackInfo {}")
    write(src,m.GETTER,"public interface BlockGetter {}")
    write(src,w.TINT,"public interface BlockAndTintGetter extends BlockGetter {}")
    for key in (m.STATE,m.POS,w.VEC):
        write(src,key,"public class "+key.rsplit("/",1)[1]+" {}")
    write(src,w.FLUID,"public class Fluid { public boolean isSame(Fluid f){return this==f;} }")
    write(src,w.STATE,"""public class FluidState { public final Fluid value;
        public FluidState(Fluid f){value=f;} public boolean is(Fluid f){return value==f;} }""")
    write(src,m.MC+"client/OptionInstance","public class OptionInstance<T> {public T v;public T get(){return v;}}")
    write(src,m.MC+"client/Options","""public class Options {
        public OptionInstance<Boolean> ao=new OptionInstance<>(); public OptionInstance<Boolean> ambientOcclusion(){return ao;}
    }""")
    write(src,m.MC+"client/Minecraft","""public class Minecraft {
        static final Minecraft GAME=new Minecraft(); public Options options=new Options();
        public static Minecraft getInstance(){return GAME;}
    }""")
    write(src,m.MC+"client/renderer/LightTexture","""public class LightTexture {
        public static int block(int n){return (n>>>4)&15;} public static int sky(int n){return (n>>>20)&15;}
        public static int pack(int b,int s){return b<<4 | s<<20;}
    }""")
    prefix=ROOT/"adapters/renderhooks/java"/BRIDGE/"renderhooks"
    files=[*src.rglob("*.java")]
    for key in jars:files.extend((prefix/key).rglob("*.java"))
    javac(dest,files,[r.path,extras,*(j.path for j in jars.values())],release=21)
    for f in (dest/BRIDGE).rglob("*.class"):
        c=ClassFile(f.read_bytes())
        check_links(c,r.getclass,(CEL,TAU))
        check_links(c,jars["supplementaries"].getclass,(w.SUPP,))
        check_links(c,jars["polytone"].getclass,(w.POLY,))
        if c.name.endswith("Lumisene"):
            require(all((method+desc).encode() in c.pool for method,desc in
                        (("updateQuad",w.UPDATE),("fluidHeight",w.HEIGHT),("render",m.MODEL_ARGS))),
                    "Stale Lumisene descriptors")
        else:require(("renderModel"+m.MODEL_ARGS).encode() in c.pool,"Stale Polytone descriptor")
    rt=root/"runtime"
    write(rt,w.SUPP+"common/fluids/FiniteFluid","public class FiniteFluid extends net.minecraft.world.level.material.Fluid {}")
    write(rt,w.MOD_FLUIDS,"""import net.mehvahdjukaar.supplementaries.common.fluids.FiniteFluid;
        public class ModFluids { static final FiniteFluid LIGHT =new FiniteFluid();
        public static final java.util.function.Supplier<FiniteFluid> LUMISENE_FLUID=()->LIGHT; }""")
    write(rt,w.MANAGER,"""import net.minecraft.world.phys.Vec3;
        public class BlockPropertiesManager {
            public Vec3 result; public Object state,world,pos;
            public Vec3 maybeModifyOffset(net.minecraft.world.level.block.state.BlockState a,
                net.minecraft.world.level.BlockGetter b,net.minecraft.core.BlockPos c){
                state=a;world=b;pos=c;return result;
            }
        }""")
    write(rt,w.POLY+"Polytone","""import net.mehvahdjukaar.polytone.content.block.BlockPropertiesManager;
        public class Polytone { public static final BlockPropertiesManager BLOCK_MODIFIERS=new BlockPropertiesManager(); }""")
    write(rt,m.CONTEXT,"""import net.minecraft.core.BlockPos;
        import net.minecraft.world.level.block.state.BlockState;
        import org.embeddedt.embeddium.api.world.EmbeddiumBlockAndTintGetter;
        public class BlockRenderContext {
            final BlockPos p=new BlockPos(); final BlockState s=new BlockState();
            final EmbeddiumBlockAndTintGetter g=new EmbeddiumBlockAndTintGetter(){};
            public BlockState state(){return s;} public EmbeddiumBlockAndTintGetter localSlice(){return g;}
            public BlockPos pos(){return p;}
        }""")
    write(rt,m.BUFFERS,"public class ChunkBuildBuffers {}")
    javac(dest,[*rt.rglob("*.java"),ROOT/"tests/settings/WorldTest.java"],[dest,r.path,extras],release=21)
    subprocess.run(["java","-Xverify:all","-cp",os.pathsep.join(map(str,[dest,r.path,extras])),"harness.WorldTest"],check=True)


if __name__=="__main__":verify(*(Path(x).resolve() for x in sys.argv[1:]))
