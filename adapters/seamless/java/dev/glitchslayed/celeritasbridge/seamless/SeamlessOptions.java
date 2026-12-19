package dev.glitchslayed.celeritasbridge.seamless;

import net.minecraft.client.Minecraft;
import net.minecraft.client.OptionInstance;
import nl.teamdiopside.seamless.Seamless;
import org.embeddedt.embeddium.impl.gui.framework.TextComponent;
import org.taumc.celeritas.api.OptionPageConstructionEvent;
import org.taumc.celeritas.api.options.OptionIdentifier;
import org.taumc.celeritas.api.options.control.TickBoxControl;
import org.taumc.celeritas.api.options.structure.OptionGroup;
import org.taumc.celeritas.api.options.structure.OptionImpl;
import org.taumc.celeritas.api.options.structure.OptionStorage;
import org.taumc.celeritas.api.options.structure.StandardOptions;

/** Reuse Fast Seamless's real vanilla OptionInstance, save callback, and localized components. */
public final class SeamlessOptions {
    private SeamlessOptions() {}
    private static boolean registered;
    private static final OptionStorage<OptionInstance<Boolean>> STORE = new OptionStorage<>() {
        public OptionInstance<Boolean> getData() { return Seamless.fastOption; }
        public void save() { Minecraft.getInstance().options.save(); }
    };

    public static synchronized void register() {
        if (registered) return;
        OptionPageConstructionEvent.BUS.addListener(event -> {
            if (!event.getId().matches(StandardOptions.Pages.GENERAL)) return;
            if (Seamless.modIds == null || Seamless.modIds.contains("optifine") || Seamless.fastOption == null) return;
            event.addGroup(OptionGroup.createBuilder().setId(OptionIdentifier.create("seamless", "outlines"))
                .add(OptionImpl.createBuilder(Boolean.class, STORE)
                    .setId(OptionIdentifier.create("seamless", "fast_seamless", Boolean.class))
                    .setName(TextComponent.literal(Seamless.FAST_SEAMLESS_TEXT.getString()))
                    .setTooltip(TextComponent.literal(Seamless.FAST_SEAMLESS_TOOLTIP.getString()))
                    .setBinding(OptionInstance::set, OptionInstance::get)
                    .setControl(TickBoxControl::new).build()).build());
        });
        registered = true;
    }
}
