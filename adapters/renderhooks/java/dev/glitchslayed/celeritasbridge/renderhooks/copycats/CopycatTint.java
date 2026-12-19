package dev.glitchslayed.celeritasbridge.renderhooks.copycats;

import com.copycatsplus.copycats.foundation.copycat.CopycatExternalContext;
import com.copycatsplus.copycats.foundation.copycat.multistate.MultiStateTextureAtlasSprite;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import net.minecraft.core.BlockPos;
import org.embeddedt.embeddium.api.world.EmbeddiumBlockAndTintGetter;
import org.embeddedt.embeddium.impl.model.color.ColorProvider;
import org.embeddedt.embeddium.impl.model.quad.ModelQuadView;
import org.embeddedt.embeddium.impl.modern.render.chunk.compile.pipeline.BlockRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(value = BlockRenderer.class, remap = false)
abstract class CopycatTint {
    @SuppressWarnings("rawtypes")
    @WrapOperation(method = "getVertexColors(Lorg/embeddedt/embeddium/impl/modern/render/chunk/compile/pipeline/BlockRenderContext;Lorg/embeddedt/embeddium/impl/model/color/ColorProvider;Lorg/embeddedt/embeddium/impl/model/quad/BakedQuadView;)[I",
            at = @At(value = "INVOKE", target = "Lorg/embeddedt/embeddium/impl/model/color/ColorProvider;getColors(Lorg/embeddedt/embeddium/api/world/EmbeddiumBlockAndTintGetter;Lnet/minecraft/core/BlockPos;Ljava/lang/Object;Lorg/embeddedt/embeddium/impl/model/quad/ModelQuadView;[I)V"),
            require = 1, allow = 1, remap = false)
    private void celeritasbridge$withCopycatMaterial(ColorProvider source, EmbeddiumBlockAndTintGetter world,
            BlockPos pos, Object state, ModelQuadView quad, int[] colors, Operation<Void> original) {
        if (!(quad.celeritas$getSprite() instanceof MultiStateTextureAtlasSprite sprite)) {
            original.call(source, world, pos, state, quad, colors);
            return;
        }
        String previous = CopycatExternalContext.getPropertyForBlockColor();
        CopycatExternalContext.setPropertyForBlockColor(sprite.getProperty());
        try {
            original.call(source, world, pos, state, quad, colors);
        } finally {
            CopycatExternalContext.setPropertyForBlockColor(previous);
        }
    }
}
