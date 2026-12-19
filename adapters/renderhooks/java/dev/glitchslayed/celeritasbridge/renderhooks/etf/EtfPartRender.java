package dev.glitchslayed.celeritasbridge.renderhooks.etf;

import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.RenderType;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import traben.entity_texture_features.features.state.ETFState;
import traben.entity_texture_features.features.texture_handlers.ETFTexture;
import traben.entity_texture_features.utils.ETFUtils2;
import traben.entity_texture_features.utils.ETFVertexConsumer;
import traben.entity_texture_features.utils.URenderTypeToVertexConsumer;

/** Surround the live model traversal, not a renderer-specific cuboid writer. */
@Mixin(value = ModelPart.class, remap = false)
abstract class EtfPartRender {
    @WrapMethod(method = "render(Lcom/mojang/blaze3d/vertex/PoseStack;Lcom/mojang/blaze3d/vertex/VertexConsumer;III)V",
            remap = false, require = 1, allow = 1)
    private void celeritasbridge$renderEtf(PoseStack pose, VertexConsumer in,
            int light, int overlay, int color, Operation<Void> original) {
        if (!RenderSystem.isOnRenderThread()) {
            // ETF's state and provider are render-thread-owned.
            original.call(pose, in, light, overlay, color);
            return;
        }
        int parentDepth = ETFState.currentModelPartDepth;
        boolean originalOverlay = parentDepth == 0 && ETFState.isIsInSpecialRenderOverlayPhase();
        ETFState.currentModelPartDepth = parentDepth + 1;
        try {
            VertexConsumer base = celeritasbridge$reacquire(in);
            if (base == null) return;
            original.call(pose, base, light, overlay, color);
            if (parentDepth != 0 || originalOverlay || !ETFState.isStateActive() ||
                    ETFState.isIsInSpecialRenderOverlayPhase() || !(base instanceof ETFVertexConsumer etf)) return;
            ETFTexture texture = etf.etf$getETFTexture();
            if (texture == null || (!texture.isEmissive() && !texture.isEnchanted())) return;
            URenderTypeToVertexConsumer provider = etf.etf$getProvider();
            if (provider == null || etf.etf$getRenderLayer() == null) return;

            // The callback reuses the original traversal and its same Celeritas / vanilla
            // writer choice. Descendants still see parent depth. ETF supplies the layer
            // and packed light, and runs its own per-effect configuration checks.
            ETFUtils2.RenderMethodForOverlay replay = (target, packedLight) -> {
                VertexConsumer out = celeritasbridge$reacquire(target);
                if (out != null) original.call(pose, out, packedLight, overlay, color);
            };
            ETFUtils2.renderEmissive(texture, provider, replay);
            ETFUtils2.renderEnchanted(texture, provider, light, replay);
        } finally {
            // Also preserve the depth owned by an outer EMF custom model when it
            // delegates a vanilla child, and unwind failed base/overlay draws.
            ETFState.currentModelPartDepth = parentDepth;
        }
    }

    @Unique
    private static VertexConsumer celeritasbridge$reacquire(VertexConsumer in) {
        if (in instanceof BufferBuilder buffer && in instanceof ETFVertexConsumer etf &&
                !((EtfBufferState) (Object) buffer).celeritasbridge$isBuilding()) {
            URenderTypeToVertexConsumer provider = etf.etf$getProvider();
            RenderType layer = etf.etf$getRenderLayer();
            if (provider != null && layer != null) return provider.getBuffer(layer);
        }
        return in;
    }
}
