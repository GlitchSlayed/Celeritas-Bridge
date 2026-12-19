package dev.glitchslayed.celeritasbridge.sspb;

import org.taumc.celeritas.api.OptionPageConstructionEvent;
import org.taumc.celeritas.api.options.OptionIdentifier;
import org.taumc.celeritas.api.options.control.ControlValueFormatter;
import org.taumc.celeritas.api.options.control.SliderControl;
import org.taumc.celeritas.api.options.control.TickBoxControl;
import org.taumc.celeritas.api.options.structure.OptionFlag;
import org.taumc.celeritas.api.options.structure.OptionGroup;
import org.taumc.celeritas.api.options.structure.OptionImpl;
import org.taumc.celeritas.api.options.structure.OptionStorage;
import org.taumc.celeritas.api.options.structure.StandardOptions;
import rynnavinx.sspb.common.client.SSPBClientMod;
import rynnavinx.sspb.common.client.options.SSPBOptions;

/** Use SSPB's real config and localized strings through Celeritas's public event bus. */
public final class ShadowOptions {
    private ShadowOptions() {}
    private static final OptionStorage<SSPBOptions> STORE = new OptionStorage<SSPBOptions>() {
        public SSPBOptions getData() { return SSPBClientMod.options(); }
        public void save() { getData().save(); }
    };

    public static void register() {
        OptionPageConstructionEvent.BUS.addListener(event -> {
            if (!event.getId().matches(StandardOptions.Pages.QUALITY)) return;
            event.addGroup(OptionGroup.createBuilder()
                .setId(OptionIdentifier.create("sspb", "sspb_page"))
                .add(OptionImpl.createBuilder(Integer.class, STORE)
                    .setId(OptionIdentifier.create("sspb", "shadowyness", Integer.class))
                    .setControl(o -> new SliderControl(o, 0, 100, 1, ControlValueFormatter.percentage()))
                    .setBinding(SSPBOptions::updateShadowyness, cfg -> cfg.shadowynessPercent)
                    .setFlags(OptionFlag.REQUIRES_RENDERER_RELOAD).build())
                .add(OptionImpl.createBuilder(Boolean.class, STORE)
                    .setId(OptionIdentifier.create("sspb", "onlyaffectpathblocks", Boolean.class))
                    .setControl(TickBoxControl::new)
                    .setBinding((cfg, value) -> cfg.onlyAffectPathBlocks = value, cfg -> cfg.onlyAffectPathBlocks)
                    .setFlags(OptionFlag.REQUIRES_RENDERER_RELOAD).build())
                .add(OptionImpl.createBuilder(Boolean.class, STORE)
                    .setId(OptionIdentifier.create("sspb", "vanillapathblocklighting", Boolean.class))
                    .setControl(TickBoxControl::new)
                    .setBinding((cfg, value) -> cfg.vanillaPathBlockLighting = value, cfg -> cfg.vanillaPathBlockLighting)
                    .setFlags(OptionFlag.REQUIRES_RENDERER_RELOAD).build())
                .build());
        });
    }
}
