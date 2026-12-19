package dev.glitchslayed.celeritasbridge.renderhooks.emf;

import net.irisshaders.iris.api.v0.IrisApi;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Never send EMF's fixed 36-byte layout down an unverified shader format path. */
@Mixin(targets = "traben.entity_model_features.models.parts.EMFSodiumVertexWriter", remap = false)
abstract class EmfShaderFormatGuard {
    @Inject(method = "isEnabled()Z", at = @At("RETURN"), cancellable = true, remap = false,
            require = 2, expect = 2, allow = 2)
    private static void celeritasbridge$useVanillaWriterWithShaders(CallbackInfoReturnable<Boolean> result) {
        if (result.getReturnValueZ() && IrisApi.getInstance().isShaderPackInUse()) {
            result.setReturnValue(false);
        }
    }
}
