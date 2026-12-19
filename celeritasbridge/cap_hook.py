"""Identifies the real FPS option and keeps stock FPS parsing, persistence and limiter."""
import json
from .classfile import Member, require
from .entity_hooks import check_layout
from .modern_hooks import public, IMPL
from .jars import digest

SHA = "da6f32a65fde3eaa0772c8e7df2daa938efcec9d46908fbaf4ccd154731de500"
STOCK = "com/rique/sodiumfpscapfix/"
AP = "org/taumc/celeritas/api/"
OP = AP+"options/structure/OptionImpl"
OI = AP+"options/OptionIdentifier"
FR = AP+"options/structure/StandardOptions$Option"
CONTROL = AP+"options/control/Control"
CTRL_ELEM = AP+"options/control/ControlElement"
GUI = IMPL+"gui/modern/SodiumGameOptionPages"
SCREEN = IMPL+"gui/modern/EmbeddiumVideoOptionsScreen"
CONTROLLER = IMPL+"gui/CeleritasVideoOptionsController"
FORMATTER = AP+"options/control/ControlValueFormatter"
SLIDER = AP+"options/control/SliderControl"
META = "META-INF/neoforge.mods.toml"
STOCK_CFG = "sodiumfpscapfix.mixins.json"


def plan(addon,renderer,dependency):
    require(addon.sha == SHA, "Unknown FPS cap fix")
    addon.unsigned()
    cfg = json.loads(addon.read(STOCK_CFG))
    required = {"MinecraftMixin","NeoForgeOptionsMixin","OptionsMixin","OptionsSubScreenMixin","OptionInstanceMixin"}
    require(required <= set(cfg["mixins"]) and cfg["plugin"]==STOCK.replace("/",".")+"mixin.SodiumFpsCapFixMixinPlugin",
            "Stock FPS limiter/options mixins changed")
    check_layout(addon.getclass(STOCK+"FpsCapConstants"),{"MIN_FPS_CAP":10,
                    "MAX_FPS_CAP":1000000,"UNLIMITED_CUTOFF":1000001})
    public(addon,STOCK+"FpsCapSupport","parseAndClamp","(Ljava/lang/String;)I",static=True)
    public(addon,STOCK+"AccurateFramerateLimiter","limitDisplayFPS","(I)V",static=True)
    public(renderer,OP,"getControl",f"()L{CONTROL};")
    public(renderer,OI,"matches",f"(L{OI};)Z")
    public(renderer,FR,"MAX_FRAMERATE",f"L{OI};",field=True,static=True)
    ui = renderer.getclass(GUI)
    field = Member(FR,"MAX_FRAMERATE",f"L{OI};",9)
    require(field in ui.references.values(),"No MAX_FRAMERATE option")
    factory = Member(FORMATTER,"fpsLimit",f"()L{FORMATTER};",11)
    candidates = [k for k in ui.methods if k[0].startswith("lambda$general$") and
                k[1]==f"(L{OP};)L{CONTROL};"]
    fps = []
    for method in candidates:
        from .classfile import calls
        if any(ui.references.get(i)==factory for _,i in calls(ui.need_method(*method))):
            fps.append(method)
    require(len(fps)==1,"Ambiguous FPS control constructor")
    ui.need_call(*fps[0], Member(SLIDER,"<init>",
         f"(L{AP}options/structure/Option;IIIL{FORMATTER};)V",10))
    renderer.getclass(SCREEN)
    public(renderer,CONTROLLER,"init","(II)V")
    public(renderer,CTRL_ELEM,"render",f"(L{IMPL}gui/framework/DrawContext;IIF)V")
    return {META:addon.read(META)+dependency.encode()},{
            "changed_entries":[META],"stock_config_sha256":digest(addon.read(STOCK_CFG)),
            "option":"MAX_FRAMERATE","range":[10,1000000],"stock_limiter_cutoff":1000001}


def witnesses(keys):
    return {OP,FR,GUI,SCREEN,CONTROLLER} if "fpscap" in keys else set()
