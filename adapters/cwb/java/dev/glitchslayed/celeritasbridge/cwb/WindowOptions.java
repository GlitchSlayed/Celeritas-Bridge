package dev.glitchslayed.celeritasbridge.cwb;

import dev.kirant.cwb.CWB;
import dev.kirant.cwb.FullscreenManager;
import dev.kirant.cwb.FullscreenMode;
import dev.kirant.cwb.util.OS;
import java.util.List;
import org.embeddedt.embeddium.impl.gui.framework.TextComponent;
import org.taumc.celeritas.api.OptionGroupConstructionEvent;
import org.taumc.celeritas.api.options.OptionIdentifier;
import org.taumc.celeritas.api.options.control.CyclingControl;
import org.taumc.celeritas.api.options.structure.Option;
import org.taumc.celeritas.api.options.structure.OptionImpact;
import org.taumc.celeritas.api.options.structure.OptionImpl;
import org.taumc.celeritas.api.options.structure.OptionStorage;
import org.taumc.celeritas.api.options.structure.StandardOptions;

/** Settings only. CWB still owns window mode transitions, config and platform-specific behavior. */
public final class WindowOptions {
    private WindowOptions() {}
    private static boolean registered;
    private static final OptionStorage<Object> STORE = new OptionStorage<Object>() {
        public Object getData() { return CWB.CONFIG; }
        public void save() { CWB.CONFIG.save(); }
    };

    public static synchronized void register() {
        if (registered) return;
        OptionGroupConstructionEvent.BUS.addListener(event -> replace(event.getOptions()));
        registered = true;
    }

    static void replace(List<Option<?>> rows) {
        int index = -1;
        for (int i = 0; i < rows.size(); i++) {
            Option<?> option = rows.get(i);
            OptionIdentifier<?> key = option.getId();
            if (key == null) continue;
            if ("cwb".equals(key.getModId()) && "fullscreen_mode".equals(key.getPath())) return;
            if (!key.matches(StandardOptions.Option.FULLSCREEN)) continue;
            // Never remove a second mod's replacement, or choose between ambiguous entries.
            if (index >= 0 || !(option.getValue() instanceof Boolean) || !option.isAvailable()) return;
            index = i;
        }
        if (index == -1) return;
        FullscreenMode[] modes = FullscreenMode.values();
        TextComponent[] labels = new TextComponent[modes.length];
        for (int i = 0; i < modes.length; i++) {
            labels[i] = TextComponent.translatable(modes[i].translationKey());
        }
        String suffix = OS.isWindows() ? ".windows" : OS.isMacOS() ? ".macos" : "";
        Option<FullscreenMode> row = OptionImpl.createBuilder(FullscreenMode.class, STORE)
            .setId(OptionIdentifier.create("cwb", "fullscreen_mode", FullscreenMode.class))
            .setName(TextComponent.translatable("cwb.options.fullscreenMode"))
            .setTooltip(TextComponent.translatable("cwb.options.fullscreenMode.tooltip" + suffix))
            .setImpact(OS.isWindows() ? OptionImpact.HIGH : OS.isMacOS() ? OptionImpact.MEDIUM : OptionImpact.LOW)
            .setControl(option -> new CyclingControl<>(option, FullscreenMode.class, labels))
            .setBinding((config, mode) -> FullscreenManager.getInstance().setFullscreenMode(mode),
                        config -> FullscreenManager.getInstance().getFullscreenMode())
            .build();
        rows.set(index, row);
    }
}
