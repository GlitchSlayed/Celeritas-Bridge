package harness;

import com.misanthropy.fastchunkgen.base.common.config.ConfigSystem;
import dev.glitchslayed.celeritasbridge.cwb.WindowOptions;
import dev.glitchslayed.celeritasbridge.fastchunkgen.FastOptions;
import dev.kirant.cwb.CWB;
import dev.kirant.cwb.FullscreenManager;
import dev.kirant.cwb.FullscreenMode;
import java.util.ArrayList;
import java.util.List;
import org.taumc.celeritas.api.OptionGUIConstructionEvent;
import org.taumc.celeritas.api.OptionGroupConstructionEvent;
import org.taumc.celeritas.api.options.OptionIdentifier;
import org.taumc.celeritas.api.options.control.TickBoxControl;
import org.taumc.celeritas.api.options.structure.*;

@SuppressWarnings({"unchecked","rawtypes"})
public class ControlTest {
    static void need(boolean ok) { if (!ok) throw new AssertionError(); }
    static Option row(List<Option<?>> opts,String name) {
        return opts.stream().filter(o -> name.equals(o.getId().getPath())).findFirst().orElseThrow();
    }
    static Option<?> toggle(OptionIdentifier<?> id,boolean available) {
        OptionStorage<Boolean> store = new OptionStorage<>() {
            public Boolean getData(){return false;}
            public void save(){throw new AssertionError("Wrong storage");}
        };
        return OptionImpl.createBuilder(Boolean.class,store).setId(id.cast())
            .setControl(TickBoxControl::new).setEnabled(available).setBinding((a,b)->{},a->a).build();
    }
    static List<Option<?>> group(Option<?>... options) {
        OptionGroup.Builder b=OptionGroup.createBuilder();
        for(Option<?> o: options)b.add(o);
        return b.build().getOptions();
    }
    public static void main(String... args) {
        WindowOptions.register(); WindowOptions.register();
        FastOptions.register(); FastOptions.register();
        Option<?> ordinary=toggle(OptionIdentifier.create("demo","unrelated",Boolean.class),true);
        Option<?> fs=toggle(StandardOptions.Option.FULLSCREEN,true);
        Option<?> disabled=toggle(StandardOptions.Option.FULLSCREEN,false);
        need(group(ordinary).get(0)==ordinary);
        need(group(disabled).get(0)==disabled);
        need(group(fs,fs).get(0)==fs);
        List<Option<?>> screen=group(ordinary,fs);
        need(screen.size()==2 && screen.get(0)==ordinary && screen.get(1)!=fs);
        Option mode=row(screen,"fullscreen_mode");
        need(mode.getValue()==FullscreenMode.OFF);
        mode.setValue(FullscreenMode.BORDERLESS);
        mode.reset();
        need(mode.getValue()==FullscreenMode.OFF && FullscreenManager.SINGLE.changes==0);
        for(FullscreenMode value:new FullscreenMode[]{FullscreenMode.BORDERLESS,FullscreenMode.EXCLUSIVE,
                                                    FullscreenMode.WINDOWED,FullscreenMode.OFF}) {
            mode.setValue(value);
            need(mode.hasChanged());
            mode.applyChanges();
            mode.getStorage().save();
            need(FullscreenManager.SINGLE.value==value);
        }
        need(CWB.CONFIG.saves==4 && FullscreenManager.SINGLE.changes==4);
        System.out.println("CWB: one row, four modes, cancellation, persistence, disabled/duplicate/non-target guards");
        List<OptionPage> pages=new ArrayList<>();
        OptionGUIConstructionEvent event=new OptionGUIConstructionEvent(pages);
        OptionGUIConstructionEvent.BUS.post(event);
        OptionGUIConstructionEvent.BUS.post(event);
        need(event.getPages().size()==1);
        OptionPage page=event.getPages().get(0);
        List<Option<?>> options=page.getOptions();
        need(options.size()==35 && page.getGroups().size()==8);
        for(Option<?> option:options)need(option.getFlags().contains(OptionFlag.REQUIRES_GAME_RESTART));
        need(ConfigSystem.values.isEmpty() && ConfigSystem.saves==0);
        Option cores=row(options,"globalexecutorparallelism");
        Option base=row(options,"threadedworldgen_enabled");
        Option io=row(options,"iosystem_replaceimpl");
        need(cores.getValue().equals(2) && io.getValue().equals(true) && base.getValue().equals(false));
        cores.setValue(7);cores.reset();need(cores.getValue().equals(2));
        need(ConfigSystem.values.isEmpty());
        cores.setValue(9);cores.applyChanges();
        need(ConfigSystem.values.get("globalExecutorParallelism").equals(9L));
        base.setValue(true);base.applyChanges();
        need(ConfigSystem.values.get("threadedWorldGen.enabled").equals(true));
        Option pause=row(options,"generaloptimizations_midtickchunktasksinterval");
        pause.setValue(0);pause.applyChanges();pause.reset();
        need(ConfigSystem.values.get("generalOptimizations.midTickChunkTasksInterval").equals(-1L));
        need(pause.getValue().equals(0));
        Option saving=row(options,"generaloptimizations_autosave_mode");
        Object[] choices=saving.getValue().getClass().getEnumConstants();
        need(choices.length==3);
        saving.setValue(choices[2]);saving.applyChanges();
        need(ConfigSystem.values.get("generalOptimizations.autoSave.mode").equals("PERIODIC"));
        ConfigSystem.values.put("generalOptimizations.autoSave.mode","UNKNOWN");
        saving.reset();need(saving.getValue()==choices[0]);
        ConfigSystem.values.put("globalExecutorParallelism", 500L);
        cores.reset();need(cores.getValue().equals(32));
        need(ConfigSystem.values.get("globalExecutorParallelism").equals(500L));
        need(!ConfigSystem.values.containsKey("generalOptimizations.overrideModernFixWorldGenAllocations"));
        cores.getStorage().save();
        need(ConfigSystem.saves==1);
        System.out.println("FastChunkGen synthetic: 35 controls, 8 groups, de-duplication, restart flags, CPU thresholds, typed writes, reset, clamp, sentinel and enum fallback");
    }
}
