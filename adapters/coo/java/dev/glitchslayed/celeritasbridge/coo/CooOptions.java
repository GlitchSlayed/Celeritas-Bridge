package dev.glitchslayed.celeritasbridge.coo;

import com.misanthropy.collections_of_optimizations.CoOConfig;
import dev.glitchslayed.celeritasbridge.Guard;
import org.taumc.celeritas.api.OptionPageConstructionEvent;
import org.taumc.celeritas.api.options.OptionIdentifier;
import org.taumc.celeritas.api.options.control.TickBoxControl;
import org.taumc.celeritas.api.options.structure.OptionFlag;
import org.taumc.celeritas.api.options.structure.OptionGroup;
import org.taumc.celeritas.api.options.structure.OptionImpact;
import org.taumc.celeritas.api.options.structure.OptionImpl;
import org.taumc.celeritas.api.options.structure.OptionStorage;
import org.taumc.celeritas.api.options.structure.StandardOptions;

/** Receives only the existing client-only register() call in stock CoO 6.0.14. */
public final class CooOptions {
    private static final String MOD = "collections_of_optimizations";
    private static boolean registered;
    private static final OptionStorage<Object> STORE = new OptionStorage<Object>() {
        private final Object token = new Object();
        public Object getData() { return token; }
        public void save() { CoOConfig.save(); }
    };

    private CooOptions() {}

    public static synchronized void register() {
        Guard.verify();
        if (registered) return;
        OptionPageConstructionEvent.BUS.addListener(CooOptions::onPage);
        registered = true;
    }

    private static void onPage(OptionPageConstructionEvent event) {
        if (!event.getId().matches(StandardOptions.Pages.QUALITY)) return;
        event.addGroup(OptionGroup.createBuilder()
            .setId(OptionIdentifier.create(MOD, "biome_blend"))
            .add(OptionImpl.createBuilder(Boolean.class, STORE)
                .setId(OptionIdentifier.create(MOD, "fast_biome_blend", Boolean.class))
                .setControl(TickBoxControl::new)
                .setBinding((unused, value) -> CoOConfig.setFastBiomeBlend(value),
                            unused -> CoOConfig.vanillaFastBiomeBlend)
                .setImpact(OptionImpact.MEDIUM)
                .setFlags(OptionFlag.REQUIRES_RENDERER_RELOAD)
                .build())
            .build());
    }
}
