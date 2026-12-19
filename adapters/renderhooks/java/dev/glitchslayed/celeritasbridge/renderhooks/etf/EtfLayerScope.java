package dev.glitchslayed.celeritasbridge.renderhooks.etf;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.MultiBufferSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import traben.entity_texture_features.features.state.ETFState;
import traben.entity_texture_features.utils.ETFUtils2;
import traben.entity_texture_features.utils.URenderTypeToVertexConsumer;

@Mixin(value = ETFUtils2.class, remap = false)
abstract class EtfLayerScope {
    @WrapOperation(method = "renderEmissive(Ltraben/entity_texture_features/features/texture_handlers/ETFTexture;Ltraben/entity_texture_features/utils/URenderTypeToVertexConsumer;Ltraben/entity_texture_features/utils/ETFUtils2$RenderMethodForOverlay;)Z",
        at = @At(value = "INVOKE", target = "Ltraben/entity_texture_features/utils/URenderTypeToVertexConsumer;getBuffer(Lnet/minecraft/client/renderer/RenderType;)Lcom/mojang/blaze3d/vertex/VertexConsumer;"),
        remap = false, require = 1, allow = 1)
    private static VertexConsumer celeritasbridge$guardLayerSelection(URenderTypeToVertexConsumer source,
            RenderType layer, Operation<VertexConsumer> original) {
        try {
            return original.call(source, layer);
        } catch (RuntimeException | Error failure) {
            // The exact stock methods push immediately before selecting the buffer
            // and pop after selection. The stock overlay-phase finally already runs
            // if the later render callback fails.
            ETFState.popRenderLayerModifyState();
            throw failure;
        }
    }

    @WrapOperation(method = "renderEnchanted(Ltraben/entity_texture_features/features/texture_handlers/ETFTexture;Ltraben/entity_texture_features/utils/URenderTypeToVertexConsumer;ILtraben/entity_texture_features/utils/ETFUtils2$RenderMethodForOverlay;)Z",
        at = @At(value = "INVOKE", target = "Lnet/minecraft/client/renderer/entity/ItemRenderer;getArmorFoilBuffer(Lnet/minecraft/client/renderer/MultiBufferSource;Lnet/minecraft/client/renderer/RenderType;Z)Lcom/mojang/blaze3d/vertex/VertexConsumer;"),
        remap = false, require = 1, allow = 1)
    private static VertexConsumer celeritasbridge$guardGlintSelection(MultiBufferSource source,
            RenderType layer, boolean glint, Operation<VertexConsumer> original) {
        try {
            return original.call(source, layer, glint);
        } catch (RuntimeException | Error failure) {
            ETFState.popRenderLayerModifyState();
            throw failure;
        }
    }
}
