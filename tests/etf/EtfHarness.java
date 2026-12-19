package dev.glitchslayed.celeritasbridge.renderhooks.etf;

import java.lang.reflect.Method;
import java.lang.reflect.InvocationTargetException;
import java.util.ArrayList;
import java.util.List;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.renderer.*;
import traben.entity_texture_features.features.state.ETFState;
import traben.entity_texture_features.features.texture_handlers.ETFTexture;
import traben.entity_texture_features.utils.*;

public final class EtfHarness {
    static final EtfPartRender SHELL = new EtfPartRender() {};
    static final PoseStack POSE = new PoseStack();
    static final TestVertex PLAIN = new TestVertex("plain");
    static final TestVertex EM = new TestVertex("emissive");
    static final TestVertex GL = new TestVertex("glint");
    static final Method WRAP = method(EtfPartRender.class,"celeritasbridge$renderEtf",
            PoseStack.class,VertexConsumer.class,int.class,int.class,int.class,Operation.class);
    static final Method LAYER = method(EtfLayerScope.class,"celeritasbridge$guardLayerSelection",
            URenderTypeToVertexConsumer.class,RenderType.class,Operation.class);
    static final Method FOIL = method(EtfLayerScope.class,"celeritasbridge$guardGlintSelection",
            MultiBufferSource.class,RenderType.class,boolean.class,Operation.class);
    static final List<String> DRAWS = new ArrayList<>();

    static Method method(Class<?> t,String n,Class<?>... p) {
        try { Method m=t.getDeclaredMethod(n,p); m.setAccessible(true); return m; }
        catch (ReflectiveOperationException e) { throw new AssertionError(e); }
    }

    static Object call(Method m,Object receiver,Object... args) {
        try { return m.invoke(receiver,args); }
        catch (InvocationTargetException e) {
            Throwable cause=e.getCause();
            if (cause instanceof RuntimeException re) throw re;
            if (cause instanceof Error er) throw er;
            throw new AssertionError(cause);
        } catch (ReflectiveOperationException e) { throw new AssertionError(e); }
    }

    static void expect(boolean ok,String label) {
        if (!ok) throw new AssertionError(label+" "+DRAWS+" depth="+ETFState.currentModelPartDepth);
    }

    static void wrap(VertexConsumer c,int light,Operation<Void> action) {
        call(WRAP,SHELL,POSE,c,light,4,0xFFAA0055,action);
    }

    static Void record(Object... args) {
        expect(args[0]==POSE && args[3].equals(4) && args[4].equals(0xFFAA0055),"Original arguments");
        DRAWS.add(((TestVertex) args[1]).label +":"+args[2]);
        return null;
    }

    static void restore() {
        ETFState.currentModelPartDepth=0; ETFState.active=true; ETFState.special=false;
        ETFState.layerDepth=0; ETFUtils2.reset(); RenderSystem.renderThread=true; DRAWS.clear();
    }

    static void expectDraws(String... values) { expect(DRAWS.equals(List.of(values)),"draw order"); }
    static void forced(Runnable fn) {
        try { fn.run(); throw new AssertionError("Missing propagated error"); }
        catch (IllegalStateException expected) { expect(expected.getMessage().equals("fixture failure"),"wrong exception"); }
    }

    public static void main(String[] args) {
        ETFTexture texture = new ETFTexture(true,true);
        RenderType baseLayer = new RenderType("base");
        URenderTypeToVertexConsumer provider = new URenderTypeToVertexConsumer(layer ->
            layer.name.equals("emissive") ? EM : layer.name.equals("glint") ? GL : PLAIN);
        ETFUtils2.providerLayers = provider;
        BufferBuilder base = new BufferBuilder("base", true,texture,provider,baseLayer);
        restore();
        // A normal Celeritas full traversal also visits children.
        wrap(base,11,a -> {
            record(a);
            wrap(PLAIN,(Integer) a[2],EtfHarness::record);
            return null;
        });
        expectDraws("base:11","plain:11","emissive:15728882","plain:15728882","glint:11","plain:11");
        expect(ETFUtils2.emissiveCount==1 && ETFUtils2.glintCount==1 && ETFState.currentModelPartDepth==0,"single pass per effect");

        restore(); ETFState.currentModelPartDepth=3;
        wrap(base,12,EtfHarness::record);
        expectDraws("base:12");
        expect(ETFState.currentModelPartDepth==3 && ETFUtils2.glintCount==0,"EMF owns parent pass");

        restore(); ETFState.special=true;
        wrap(base,13,EtfHarness::record);
        expectDraws("base:13");
        expect(ETFState.special && ETFUtils2.emissiveCount==0,"shader/overlay replay doesn't recurse");

        restore(); ETFState.active=false;
        wrap(base,14,EtfHarness::record); expectDraws("base:14");
        expect(ETFUtils2.glintCount==0,"ETF disabled");

        restore(); RenderSystem.renderThread=false; ETFState.currentModelPartDepth=4;
        wrap(base,15,EtfHarness::record); expectDraws("base:15");
        expect(ETFState.currentModelPartDepth==4 && ETFUtils2.glintCount==0,"off thread untouched");

        restore();
        BufferBuilder stale = new BufferBuilder("stale",false,texture,provider,baseLayer);
        wrap(stale,16,EtfHarness::record); expectDraws("plain:16");
        URenderTypeToVertexConsumer replacement = new URenderTypeToVertexConsumer(layer -> new BufferBuilder("replacement",true,texture,provider,baseLayer));
        wrap(new BufferBuilder("stale",false,texture,replacement,baseLayer),17,EtfHarness::record);
        expectDraws("plain:16","replacement:17","emissive:15728882","glint:17");
        wrap(new BufferBuilder("stale",false,texture,new URenderTypeToVertexConsumer(layer -> null),baseLayer),18,EtfHarness::record);
        expect(DRAWS.size()==4,"no null draw");

        restore(); ETFState.currentModelPartDepth=2;
        forced(() -> wrap(base,19,a -> { throw new IllegalStateException("fixture failure"); }));
        expect(ETFState.currentModelPartDepth==2 && ETFUtils2.emissiveCount==0,"base failure restores EMF depth");

        restore();
        forced(() -> wrap(base,20,a -> {
            record(a);
            if (a[1]==EM) throw new IllegalStateException("fixture failure");
            return null;
        }));
        expectDraws("base:20","emissive:15728882");
        expect(ETFState.currentModelPartDepth==0 && !ETFState.special && ETFUtils2.glintCount==0,"overlay failure clears state");

        restore();
        ETFState.layerDepth=2;
        Operation<VertexConsumer> normal = a -> {
            expect(a[0]==provider && a[1]==baseLayer,"original buffer args");
            return PLAIN;
        };
        expect(call(LAYER,null,provider,baseLayer,normal)==PLAIN && ETFState.layerDepth==2,"normal pop remains stock");
        Operation<VertexConsumer> fail = a -> { throw new IllegalStateException("fixture failure"); };
        forced(() -> call(LAYER,null,provider,baseLayer,fail));
        expect(ETFState.layerDepth==1,"only own failed emissive scope popped");
        forced(() -> call(FOIL,null,provider.delegate,baseLayer,true,fail));
        expect(ETFState.layerDepth==0,"only own failed glint scope popped");
        System.out.println("Ten isolated adapter behavior scenarios passed; no transformed client or GPU was run.");
    }
}
