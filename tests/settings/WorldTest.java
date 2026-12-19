package harness;

import com.llamalad7.mixinextras.sugar.ref.LocalRef;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import dev.glitchslayed.celeritasbridge.renderhooks.polytone.VisualOffset;
import dev.glitchslayed.celeritasbridge.renderhooks.supplementaries.Lumisene;
import net.mehvahdjukaar.polytone.Polytone;
import net.mehvahdjukaar.supplementaries.reg.ModFluids;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.Vec3;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockRenderContext;
import org.embeddedt.embeddium.impl.model.light.LightMode;
import org.embeddedt.embeddium.impl.model.light.data.QuadLightData;
import java.lang.reflect.Method;

public class WorldTest {
    static void check(boolean ok) { if(!ok)throw new AssertionError(); }
    static Method get(Class<?> cls,String suffix) {
        for (var method : cls.getDeclaredMethods()) {
            if (!method.getName().endsWith("$"+suffix)) continue;
            method.setAccessible(true);
            return method;
        }
        throw new AssertionError(suffix);
    }
    static class Ref implements LocalRef<Vec3> {
        Vec3 v=new Vec3(); int writes;
        public Vec3 get(){return v;}
        public void set(Vec3 x){v=x; writes++;}
    }
    public static void main(String[] args) throws Exception {
        var offset=get(VisualOffset.class,"visualOffset");
        VisualOffset adapter=new VisualOffset(){};
        var ctx=new BlockRenderContext();
        Ref ref=new Ref();
        var old=ref.get();
        var manager=Polytone.BLOCK_MODIFIERS;
        offset.invoke(adapter,ctx,null,null,ref);
        check(ref.get()==old && ref.writes==0 && manager.pos==ctx.pos() &&
                manager.world==ctx.localSlice() && manager.state==ctx.state());
        manager.result=new Vec3();
        offset.invoke(adapter,ctx,null,null,ref);
        check(ref.get()==manager.result && ref.writes==1);

        Lumisene fluid=new Lumisene(){};
        var glow=get(Lumisene.class,"glow");
        var height=get(Lumisene.class,"height");
        var ao=get(Lumisene.class,"ao");
        var material=ModFluids.LUMISENE_FLUID.get();
        var water=new Fluid();
        var lava=new Fluid();
        int[] calls={0};
        Operation<Boolean> test=values->{calls[0]++; return values[0]==values[1];};
        for (Fluid a:new Fluid[]{water,lava,material}) {
            for (Fluid b:new Fluid[]{water,lava,material}) {
                check((Boolean)height.invoke(fluid,a,b,test)==(a==b || b==material));
            }
            for(boolean opt : new boolean[]{false,true}) {
                Minecraft.getInstance().options.ao.v=opt;
                for (LightMode mode:LightMode.values()) {
                    check(ao.invoke(fluid,mode,a)==(a==material?(opt?LightMode.SMOOTH:LightMode.FLAT):mode));
                }
            }
        }
        check(calls[0]==9);
        var light=new QuadLightData();
        var field=Lumisene.class.getDeclaredField("quadLightData");
        field.setAccessible(true);field.set(fluid,light);
        check(light.lm.length==4 && light.br.length==4);
        int cases=0;
        for(Fluid f:new Fluid[]{material,water,lava}) {
            for(int sky=0;sky<16;sky++)for(int block=0;block<16;block++) {
                for(int i=0;i<4;i++) {
                    light.lm[i]=LightTexture.pack((block+i)&15,sky);
                    light.br[i]=i/4f;
                }
                glow.invoke(fluid,null,new FluidState(f));
                for(int i=0;i<4;i++) {
                    int src=(block+i)&15, expected=f==material?Math.max(8,src):src;
                    check(light.lm[i]==LightTexture.pack(expected,sky));
                    check(light.br[i]==(f==material?1f:i/4f));
                    cases++;
                }
            }
        }
        check(cases==3072);
        System.out.println("Polytone local view + fallback; Lumisene 9 height, 12 AO and 3072 vertex-light checks, isolated callbacks");
    }
}
