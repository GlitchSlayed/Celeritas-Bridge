package dev.glitchslayed.celeritasbridge.fastchunkgen;

import com.misanthropy.fastchunkgen.base.ModuleEntryPoint;
import com.misanthropy.fastchunkgen.base.common.config.ConfigSystem;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.embeddedt.embeddium.impl.gui.framework.TextComponent;
import org.taumc.celeritas.api.OptionGUIConstructionEvent;
import org.taumc.celeritas.api.options.OptionIdentifier;
import org.taumc.celeritas.api.options.control.ControlValueFormatter;
import org.taumc.celeritas.api.options.control.CyclingControl;
import org.taumc.celeritas.api.options.control.SliderControl;
import org.taumc.celeritas.api.options.control.TickBoxControl;
import org.taumc.celeritas.api.options.structure.Option;
import org.taumc.celeritas.api.options.structure.OptionFlag;
import org.taumc.celeritas.api.options.structure.OptionGroup;
import org.taumc.celeritas.api.options.structure.OptionImpl;
import org.taumc.celeritas.api.options.structure.OptionPage;
import org.taumc.celeritas.api.options.structure.OptionStorage;

/** A separate native page, never a replacement for generation, scheduler, I/O or ModernFix. */
public final class FastOptions {
    private FastOptions() {}
    private static final String MOD = "fastchunkgen";
    private static boolean registered;
    private static final OptionStorage<Object> STORE = new OptionStorage<>() {
        public Object getData() { return ConfigSystem.class; }
        public void save() { ConfigSystem.saveToDisk(); }
    };

    public static synchronized void register() {
        if (registered) return;
        List<String[]> spec = load();
        OptionGUIConstructionEvent.BUS.addListener(event -> {
            for (OptionPage page : event.getPages()) {
                if (page.getId() != null && MOD.equals(page.getId().getModId())) return;
            }
            Map<String, OptionGroup.Builder> sections = new LinkedHashMap<>();
            for (String[] row : spec) {
                sections.computeIfAbsent(row[0], name -> OptionGroup.createBuilder()
                    .setId(OptionIdentifier.create(MOD, name))).add(control(row));
            }
            List<OptionGroup> groups = new ArrayList<>();
            for (OptionGroup.Builder builder : sections.values()) groups.add(builder.build());
            event.addPage(new OptionPage(OptionIdentifier.create(MOD, "settings"),
                TextComponent.literal("FastChunkGen"), groups));
        });
        registered = true;
    }

    private static List<String[]> load() {
        List<String[]> spec = new ArrayList<>();
        InputStream in = FastOptions.class.getClassLoader().getResourceAsStream("celeritasbridge.fastchunkgen");
        if (in == null) throw new IllegalStateException("Missing FastChunkGen option schema");
        try (BufferedReader rows = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
            String line;
            while ((line = rows.readLine()) != null) {
                String[] parts = line.split("\\|", -1);
                if (parts.length != 8) throw new IllegalStateException("Malformed FastChunkGen option schema");
                spec.add(parts);
            }
        } catch (IOException ex) {
            throw new IllegalStateException("Could not load FastChunkGen settings", ex);
        }
        if (spec.isEmpty()) throw new IllegalStateException("Empty FastChunkGen option schema");
        return List.copyOf(spec);
    }

    enum Saving { VANILLA, ENHANCED, PERIODIC }

    static Saving readSaving(String key) {
        try { return Saving.valueOf(ConfigSystem.readString(key, "VANILLA")); }
        catch (IllegalArgumentException ex) { return Saving.VANILLA; }
    }

    static int numeric(long current, int lo, int hi, boolean off) {
        if (off && current < 0) return 0;
        return (int) Math.min(hi, Math.max(lo, current));
    }

    static long encoded(int value, boolean off) { return off && value == 0 ? -1L : value; }

    private static <T> OptionImpl.Builder<Object,T> builder(String[] row, Class<T> type) {
        String id = row[1].toLowerCase(Locale.ROOT).replace('.', '_');
        return OptionImpl.createBuilder(type, STORE)
            .setId(OptionIdentifier.create(MOD, id, type))
            .setName(TextComponent.literal(row[7]))
            .setTooltip(TextComponent.literal("FastChunkGen: " + row[1] + ". Restart Minecraft to apply."))
            .setFlags(OptionFlag.REQUIRES_GAME_RESTART);
    }

    static Option<?> control(String[] row) {
        String key = row[1];
        int workers = Math.max(1, ModuleEntryPoint.defaultParallelism);
        if ("bool".equals(row[2])) {
            boolean initial = switch (row[3]) {
                case "cpu2" -> workers >= 2;
                case "cpu3" -> workers >= 3;
                case "true" -> true;
                case "false" -> false;
                default -> throw new IllegalArgumentException("Unknown Boolean fallback " + key);
            };
            return builder(row, Boolean.class).setControl(TickBoxControl::new)
                .setBinding((unused, value) -> ConfigSystem.write(key, value),
                             unused -> ConfigSystem.readBoolean(key, initial)).build();
        }
        if ("cycling".equals(row[2])) {
            TextComponent[] labels = { TextComponent.literal("Vanilla"), TextComponent.literal("Idle time"),
                                       TextComponent.literal("Periodic") };
            return builder(row, Saving.class).setControl(o -> new CyclingControl<>(o, Saving.class, labels))
                .setBinding((unused, value) -> ConfigSystem.write(key, value.name()), unused -> readSaving(key))
                .build();
        }
        boolean off = "sliderDisabledAtZero".equals(row[2]);
        if (!off && !"slider".equals(row[2])) throw new IllegalArgumentException("Unexpected control " + key);
        long initial = "cpu".equals(row[3]) ? workers : Long.parseLong(row[3]);
        int lo = Integer.parseInt(row[4]), hi = Integer.parseInt(row[5]), step = Integer.parseInt(row[6]);
        ControlValueFormatter style = off ? ControlValueFormatter.quantityOrDisabled("ns", "Off")
            : key.endsWith("autoSave.delay") ? ControlValueFormatter.quantityOrDisabled("ms", "Off")
            : ControlValueFormatter.number();
        return builder(row, Integer.class).setControl(o -> new SliderControl(o, lo, hi, step, style))
            .setBinding((unused, value) -> ConfigSystem.write(key, encoded(value, off)),
                         unused -> numeric(ConfigSystem.readLong(key, initial), lo, hi, off)).build();
    }
}
