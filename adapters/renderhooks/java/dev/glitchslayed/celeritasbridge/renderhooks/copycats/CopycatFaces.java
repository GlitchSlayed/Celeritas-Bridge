package dev.glitchslayed.celeritasbridge.renderhooks.copycats;

import com.copycatsplus.copycats.foundation.copycat.ICopycatBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockOcclusionCache;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(value = BlockOcclusionCache.class, remap = false, priority = 1100)
abstract class CopycatFaces {
    @Inject(method = "shouldDrawSide(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/BlockGetter;Lnet/minecraft/core/BlockPos;Lnet/minecraft/core/Direction;)Z",
            at = @At("HEAD"), cancellable = true, order = 900, require = 1, allow = 1, remap = false)
    private void celeritasbridge$preserveCopycatFace(BlockState state, BlockGetter view, BlockPos pos,
            Direction face, CallbackInfoReturnable<Boolean> result) {
        // Preserve the original renderer hook: connected/multistate quads decide their own visibility.
        if (state.getBlock() instanceof ICopycatBlock) result.setReturnValue(true);
    }
}
