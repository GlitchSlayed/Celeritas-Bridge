package dev.glitchslayed.celeritasbridge.renderhooks.polytone;

import com.llamalad7.mixinextras.sugar.Local;
import com.llamalad7.mixinextras.sugar.ref.LocalRef;
import net.mehvahdjukaar.polytone.Polytone;
import net.minecraft.world.phys.Vec3;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockRenderContext;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockRenderer;
import org.embeddedt.embeddium.impl.render.chunk.compile.ChunkBuildBuffers;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Use the same worker-local block view as Celeritas, not a client-world singleton. */
@Mixin(value = BlockRenderer.class, remap = false)
public abstract class VisualOffset {
    @Inject(method = "renderModel(Lorg/embeddedt/embeddium/impl/modern/render/chunk/compile/pipeline/BlockRenderContext;Lorg/embeddedt/embeddium/impl/render/chunk/compile/ChunkBuildBuffers;)V",
            at = @At(value = "INVOKE", target = "Ljava/util/List;clear()V", remap = false),
            require = 1, allow = 1, remap = false)
    private void celeritasbridge$visualOffset(BlockRenderContext ctx, ChunkBuildBuffers buffers,
            CallbackInfo info, @Local LocalRef<Vec3> offset) {
        Vec3 replacement = Polytone.BLOCK_MODIFIERS.maybeModifyOffset(ctx.state(), ctx.localSlice(), ctx.pos());
        if (replacement != null) offset.set(replacement);
    }
}
