package dev.glitchslayed.celeritasbridge;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.common.Mod;

@Mod(value = Guard.ID, dist = Dist.CLIENT)
public final class NeoClient {
    public NeoClient() {
        Guard.verify();
        Guard.registerOptional("cwb", "cwb.WindowOptions");
        Guard.registerOptional("seamless", "seamless.SeamlessOptions");
        if (NeoClient.class.getClassLoader().getResource("celeritasbridge.native-wheels") != null) {
            try {
                Class.forName("dev.glitchslayed.celeritasbridge.wheels.WheelListener")
                    .getMethod("register").invoke(null);
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("Incomplete Celeritas Bridge Flywheel integration", e);
            }
        }
        // This adapter exists only in builds prepared with the exact SSPB profile.
        if (NeoClient.class.getClassLoader().getResource("celeritasbridge.sspb.options") != null) {
            try {
                Class.forName("dev.glitchslayed.celeritasbridge.sspb.ShadowOptions")
                    .getMethod("register").invoke(null);
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("Incomplete Celeritas Bridge SSPB build", e);
            }
        }
    }
}
