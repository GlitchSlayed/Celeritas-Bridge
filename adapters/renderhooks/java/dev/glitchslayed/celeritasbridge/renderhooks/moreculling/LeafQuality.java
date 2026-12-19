package dev.glitchslayed.celeritasbridge.renderhooks.moreculling;

import ca.fxco.moreculling.utils.CullingUtils;
import org.embeddedt.embeddium.impl.mixin.features.options.render_layers.ItemBlockRenderTypesAccessor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(value = CullingUtils.class, remap = false)
abstract class LeafQuality {
    @Inject(method = "areLeavesOpaque()Z", at = @At("HEAD"), cancellable = true,
            require = 1, allow = 1, remap = false)
    private static void celeritasbridge$useRendererLeafQuality(CallbackInfoReturnable<Boolean> result) {
        result.setReturnValue(!ItemBlockRenderTypesAccessor.celeritas$areLeavesFancy());
    }
}
