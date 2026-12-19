package dev.glitchslayed.celeritasbridge.renderhooks.supplementaries;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;
import net.mehvahdjukaar.supplementaries.reg.ModFluids;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.FluidState;
import org.embeddedt.embeddium.impl.model.light.LightMode;
import org.embeddedt.embeddium.impl.model.light.data.QuadLightData;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.FluidRenderer;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** All three Lumisene hooks move together. No global light or other-fluid override. */
@Mixin(value = FluidRenderer.class, remap = false)
public abstract class Lumisene {
    @Shadow @Final private QuadLightData quadLightData;

    @WrapOperation(method = "fluidHeight(Lnet/minecraft/world/level/BlockAndTintGetter;Lnet/minecraft/world/level/material/Fluid;Lnet/minecraft/core/BlockPos;Lnet/minecraft/core/Direction;)F",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/material/Fluid;isSame(Lnet/minecraft/world/level/material/Fluid;)Z", remap = false),
            require = 2, allow = 2, remap = false)
    private boolean celeritasbridge$height(Fluid current, Fluid other, Operation<Boolean> original) {
        if (original.call(current, other)) return true;
        return other.isSame(ModFluids.LUMISENE_FLUID.get());
    }

    @ModifyArg(method = "render(Lorg/embeddedt/embeddium/impl/modern/render/chunk/compile/pipeline/BlockRenderContext;Lorg/embeddedt/embeddium/impl/render/chunk/compile/ChunkBuildBuffers;)V",
            at = @At(value = "INVOKE", target = "Lorg/embeddedt/embeddium/impl/model/light/LightPipelineProvider;getLighter(Lorg/embeddedt/embeddium/impl/model/light/LightMode;)Lorg/embeddedt/embeddium/impl/model/light/LightPipeline;", remap = false),
            index = 0, require = 1, allow = 1, remap = false)
    private LightMode celeritasbridge$ao(LightMode original, @Local Fluid fluid) {
        if (fluid != ModFluids.LUMISENE_FLUID.get()) return original;
        return Minecraft.getInstance().options.ambientOcclusion().get() ? LightMode.SMOOTH : LightMode.FLAT;
    }

    @Inject(method = "updateQuad(Lorg/embeddedt/embeddium/impl/model/quad/ModelQuadView;Lorg/embeddedt/embeddium/api/world/EmbeddiumBlockAndTintGetter;Lnet/minecraft/core/BlockPos;Lorg/embeddedt/embeddium/impl/model/light/LightPipeline;Lorg/embeddedt/embeddium/impl/model/quad/properties/ModelQuadFacing;FLorg/embeddedt/embeddium/impl/model/color/ColorProvider;Lnet/minecraft/world/level/material/FluidState;Z)V",
            at = @At(value = "INVOKE", target = "Lorg/embeddedt/embeddium/impl/model/color/ColorProvider;getColors(Lorg/embeddedt/embeddium/api/world/EmbeddiumBlockAndTintGetter;Lnet/minecraft/core/BlockPos;Ljava/lang/Object;Lorg/embeddedt/embeddium/impl/model/quad/ModelQuadView;[I)V", shift = At.Shift.AFTER, remap = false),
            require = 1, allow = 1, remap = false)
    private void celeritasbridge$glow(CallbackInfo info, @Local(argsOnly = true) FluidState state) {
        if (!state.is(ModFluids.LUMISENE_FLUID.get())) return;
        // The pinned Embeddium hook uses 8, not the separate fake world-light constant.
        for (int vertex = 0; vertex < quadLightData.lm.length; vertex++) {
            int packed = quadLightData.lm[vertex];
            int block = Math.max(8, LightTexture.block(packed));
            quadLightData.lm[vertex] = LightTexture.pack(block, LightTexture.sky(packed));
            quadLightData.br[vertex] = 1.0F;
        }
    }
}
