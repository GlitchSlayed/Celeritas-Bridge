package dev.glitchslayed.celeritasbridge.renderhooks.bitspose;

import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import dev.qwxon.bitsntracks.client.BntShaderHand;
import dev.qwxon.bitsntracks.client.BntShaderHand.Pass;
import com.mojang.blaze3d.vertex.PoseStack;
import net.irisshaders.iris.pathways.HandRenderer;
import net.irisshaders.iris.pipeline.WorldRenderingPipeline;
import net.minecraft.client.Camera;
import net.minecraft.client.renderer.GameRenderer;
import org.spongepowered.asm.mixin.Mixin;

/** Keep the original suspension tool's translucency check. Only supply the combined-stage scope. */
@Mixin(value = HandRenderer.class, remap = false)
public abstract class BitsHand {
    @WrapMethod(method = "render", require = 1, remap = false)
    private void bridge$hand(HandRenderer.Stage stage, PoseStack matrix, float frame, Camera camera,
                             GameRenderer game, WorldRenderingPipeline pipeline, Operation<Void> call) {
        Pass prior = BntShaderHand.pass();
        BntShaderHand.begin(stage == HandRenderer.Stage.SOLID ? Pass.SOLID : Pass.TRANSLUCENT);
        try {
            call.call(stage, matrix, frame, camera, game, pipeline);
        } finally {
            if (prior == Pass.NONE) BntShaderHand.end();
            else BntShaderHand.begin(prior);
        }
    }
}
