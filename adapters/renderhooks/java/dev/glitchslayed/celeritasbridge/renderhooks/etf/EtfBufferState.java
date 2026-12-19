package dev.glitchslayed.celeritasbridge.renderhooks.etf;

import com.mojang.blaze3d.vertex.BufferBuilder;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(value = BufferBuilder.class, remap = false)
public interface EtfBufferState {
    @Accessor("building")
    boolean celeritasbridge$isBuilding();
}
