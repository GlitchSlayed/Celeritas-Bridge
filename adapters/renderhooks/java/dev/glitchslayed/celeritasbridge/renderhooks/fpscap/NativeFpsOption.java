package dev.glitchslayed.celeritasbridge.renderhooks.fpscap;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import org.taumc.celeritas.api.options.control.Control;
import org.taumc.celeritas.api.options.structure.Option;
import org.taumc.celeritas.api.options.structure.OptionImpl;
import org.taumc.celeritas.api.options.structure.StandardOptions;

@Mixin(value = OptionImpl.class, remap = false)
abstract class NativeFpsOption {
    @Unique private CapControl celeritasbridge$editor;
    @SuppressWarnings({"unchecked","rawtypes"})
    @Inject(method = "getControl()Lorg/taumc/celeritas/api/options/control/Control;",
            at = @At("HEAD"), cancellable = true, require = 1, allow = 1, remap = false)
    private void celeritasbridge$editOnlyMaxFps(CallbackInfoReturnable<Control> result) {
        Option<?> option = (Option<?>) (Object) this;
        if (!option.getId().matches(StandardOptions.Option.MAX_FRAMERATE) ||
                !(option.getValue() instanceof Integer)) return;
        if (celeritasbridge$editor==null) {
            celeritasbridge$editor = new CapControl((Option<Integer>) option);
        }
        result.setReturnValue(celeritasbridge$editor);
    }
}
