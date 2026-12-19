package dev.glitchslayed.celeritasbridge;

import net.minecraftforge.fml.common.Mod;

@Mod(Guard.ID)
public final class ForgeClient {
    public ForgeClient() {
        Guard.verify();
        Guard.registerOptional("fastchunkgen", "fastchunkgen.FastOptions");
    }
}
