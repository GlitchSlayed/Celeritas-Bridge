package dev.glitchslayed.celeritasbridge.wheels;

import net.minecraft.client.Minecraft;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

public final class WheelListener {
    private static int ticks;
    private WheelListener() {}

    public static void register() {
        NeoForge.EVENT_BUS.addListener(WheelListener::afterTick);
    }

    private static void afterTick(ClientTickEvent.Post event) {
        if (++ticks < 100) return;
        ticks = 0;
        if (Minecraft.getInstance().level != null) WheelStatus.sample();
    }
}
