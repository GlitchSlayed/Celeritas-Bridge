package dev.glitchslayed.celeritasbridge.renderhooks.fwa;

import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import fr.madu59.fwa.FancyWorldAnimationsClient;
import fr.madu59.fwa.rendering.AnimationRenderer;
import net.minecraft.client.resources.model.BakedModel;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockRenderContext;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockRenderer;
import org.embeddedt.embeddium.impl.render.chunk.compile.ChunkBuildBuffers;
import org.spongepowered.asm.mixin.Mixin;

@Mixin(value = BlockRenderer.class, remap = false)
abstract class FwaModel {
    @WrapMethod(method = "renderModel(Lorg/embeddedt/embeddium/impl/modern/render/chunk/compile/pipeline/BlockRenderContext;Lorg/embeddedt/embeddium/impl/render/chunk/compile/ChunkBuildBuffers;)V",
            require = 1, allow = 1, remap = false)
    private void celeritasbridge$hideAnimatingStaticModel(BlockRenderContext context, ChunkBuildBuffers buffers,
            Operation<Void> original) {
        if (!FancyWorldAnimationsClient.shouldCancelBlockRendering(context.pos())) {
            original.call(context, buffers);
            return;
        }
        BakedModel previous = context.model();
        if (previous == null) {
            original.call(context, buffers);
            return;
        }
        context.model(AnimationRenderer.getInvisibleModel(previous, context.state()));
        try {
            original.call(context, buffers);
        } finally {
            context.model(previous); // Celeritas reuses the context on the worker thread.
        }
    }
}
