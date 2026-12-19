package harness;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import dev.glitchslayed.celeritasbridge.seamless.SeamlessOptions;
import dev.qwxon.bitsntracks.client.BntShaderHand;
import dev.qwxon.bitsntracks.client.BntShaderHand.Pass;
import net.irisshaders.iris.pathways.HandRenderer.Stage;
import net.minecraft.client.Minecraft;
import nl.teamdiopside.seamless.Seamless;
import org.embeddedt.embeddium.impl.gui.framework.TextComponent;
import org.taumc.celeritas.api.OptionPageConstructionEvent;
import org.taumc.celeritas.api.options.structure.*;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;

@SuppressWarnings({"unchecked","rawtypes"})
public class HandTest {
    static final class Pose extends dev.glitchslayed.celeritasbridge.renderhooks.bitspose.BitsHand {}
    static final class Matrix extends dev.glitchslayed.celeritasbridge.renderhooks.bitsmatrix.BitsHand {}
    static void need(boolean ok){if(!ok)throw new AssertionError();}
    static void hand(Object adapter) throws ReflectiveOperationException {
        Method render=adapter.getClass().getSuperclass().getDeclaredMethods()[0];
        render.setAccessible(true);
        for (Stage stage : Stage.values()) {
            int[] calls={0};
            Pass want=stage==Stage.SOLID ? Pass.SOLID : Pass.TRANSLUCENT;
            Operation<Void> operation = args -> {
                need(args.length==6 && args[0]==stage && Float.valueOf(0.5f).equals(args[2]));
                need(BntShaderHand.pass()==want);
                calls[0]++;
                return null;
            };
            render.invoke(adapter,stage,null,0.5f,null,null,null,operation);
            need(calls[0]==1 && BntShaderHand.pass()==Pass.NONE);
            BntShaderHand.begin(Pass.TRANSLUCENT);
            Operation<Void> failure=args -> { throw new ArithmeticException(); };
            try {
                render.invoke(adapter,stage,null,0.5f,null,null,null,failure);
                throw new AssertionError("Failure suppressed");
            } catch (InvocationTargetException expected) {
                need(expected.getCause() instanceof ArithmeticException);
            }
            need(BntShaderHand.pass()==Pass.TRANSLUCENT);
            BntShaderHand.end();
        }
    }
    static OptionPageConstructionEvent general(){
        OptionPageConstructionEvent event = new OptionPageConstructionEvent(StandardOptions.Pages.GENERAL,TextComponent.literal("General"));
        OptionPageConstructionEvent.BUS.post(event);
        return event;
    }
    public static void main(String[] args) throws ReflectiveOperationException {
        hand(new Pose());hand(new Matrix());
        System.out.println("Actual Bits pass holder: two stages, exactly once, nested state and throwing renderer cleanup");
        SeamlessOptions.register();SeamlessOptions.register();
        Seamless.modIds.add("optifine");
        need(general().getAdditionalGroups().isEmpty());
        Seamless.modIds.clear();
        OptionPageConstructionEvent screen=general();
        need(screen.getAdditionalGroups().size()==1);
        Option row=screen.getAdditionalGroups().get(0).getOptions().get(0);
        row.setValue(true);
        need(!Seamless.fastOption.get());
        row.applyChanges();row.getStorage().save();
        need(Seamless.fastOption.get() && Minecraft.getInstance().options.saved==1);
        System.out.println("Seamless: General-only option, OptiFine suppression, deferred write + save on simulated vanilla endpoint");
    }
}
