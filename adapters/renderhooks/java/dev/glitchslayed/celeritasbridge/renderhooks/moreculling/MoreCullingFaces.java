package dev.glitchslayed.celeritasbridge.renderhooks.moreculling;

import ca.fxco.moreculling.MoreCulling;
import ca.fxco.moreculling.api.blockstate.MoreStateCulling;
import ca.fxco.moreculling.utils.CullingUtils;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockOcclusionCache;
import org.embeddedt.embeddium.impl.util.ModernBlockPosUtil;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(value = BlockOcclusionCache.class, remap = false, priority = 900)
abstract class MoreCullingFaces {
    @Shadow @Final private BlockPos.MutableBlockPos cpos;

    @Inject(method = "shouldDrawSide(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/BlockGetter;Lnet/minecraft/core/BlockPos;Lnet/minecraft/core/Direction;)Z",
            at = @At("HEAD"), cancellable = true, require = 1, allow = 1, remap = false)
    private void celeritasbridge$delegateFaceCulling(BlockState state, BlockGetter view, BlockPos pos,
            Direction face, CallbackInfoReturnable<Boolean> result) {
        if (MoreCulling.CONFIG != null && MoreCulling.CONFIG.useBlockStateCulling &&
            (Object) state instanceof MoreStateCulling culling && culling.moreculling$canCull()) {
            // Celeritas reuses one cache/position per chunk worker; allocate nothing per face.
            ModernBlockPosUtil.setWithOffset(cpos, pos, face);
            result.setReturnValue(CullingUtils.shouldDrawSideCulling(state, view, pos, face, cpos));
        }
    }
}
