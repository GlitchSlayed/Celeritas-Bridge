package dev.glitchslayed.celeritasbridge.wheels;

import dev.engine_room.flywheel.api.backend.Backend;
import dev.engine_room.flywheel.api.backend.BackendManager;
import net.irisshaders.iris.api.v0.IrisApi;
import net.irisshaders.iris.compat.flywheel.ClrwlBackend;
import net.irisshaders.iris.compat.flywheel.Colorwheel;

/** Never force a backend, edit shaders or treat an Iris mod ID as proof of acceleration. */
public final class WheelStatus {
    private WheelStatus() {}
    private static String previous;

    static String classify(boolean detected, boolean enabled, boolean shaders, boolean instanced, boolean indirect) {
        if (!detected) return "flywheel-not-detected";
        if (!enabled) return "flywheel-off";
        if (!shaders) return "shaders-off";
        if (indirect) return "native-indirect";
        if (instanced) return "native-instancing";
        return "shaders-on-no-native-backend";
    }

    public static void sample() {
        boolean detected = Colorwheel.isFlywheelLoaded();
        boolean enabled = detected && BackendManager.isBackendOn();
        boolean shaders = IrisApi.getInstance().isShaderPackInUse();
        Backend active = enabled && shaders ? BackendManager.currentBackend() : null;
        String status = classify(detected, enabled, shaders,
            active != null && active == ClrwlBackend.IRIS_INSTANCING,
            active != null && active == ClrwlBackend.IRIS_INDIRECT);
        if (!status.equals(previous)) {
            previous = status;
            System.out.println("[Celeritas Bridge] Flywheel: " + status);
        }
    }
}
