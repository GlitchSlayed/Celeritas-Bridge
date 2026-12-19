package dev.glitchslayed.celeritasbridge;

import net.fabricmc.api.ClientModInitializer;

public final class FabricClient implements ClientModInitializer {
    @Override public void onInitializeClient() {
        Guard.verify();
        Guard.registerOptional("cwb", "cwb.WindowOptions");
    }
}
