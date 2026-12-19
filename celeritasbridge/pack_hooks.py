"""Narrow 1.21.1 NeoForge owner ports. No speculative fallback/disabling on new renderer shapes."""
import json
from .classfile import require, Member, calls
from .modern_hooks import public, RENDERER, MODEL_ARGS, STATE
from .jars import digest

META = "META-INF/neoforge.mods.toml"
BITS_SHA = "6b3dbe089175b8710ab5bb6400b9ba3ab6335e64b2545056013038f8e083efa5"
TERRAIN_SHA = "6f439e78d40d46ba36966ea230f595d36c5bd2b6008f673117caca13a5827df3"
BITS = "dev/qwxon/bitsntracks/"
SHADER = BITS+"client/BntShaderHand"
BITS_HOOK = BITS+"mixin/compat/ColorwheelInstancePageMixin"
SPLIT_HOOK = BITS+"mixin/compat/IrisHandRendererMixin"
IRIS = "net/irisshaders/iris/"
OLD = "dev/djefrey/colorwheel/"
NATIVE = IRIS+"compat/flywheel/"
PAGE = "indirect/ClrwlIndirectInstancer$InstancePage"
ATOM = "dev/engine_room/flywheel/backend/util/AtomicBitSet"
HAND = IRIS+"pathways/HandRenderer"
STAGE = HAND+"$Stage"
API = IRIS+"api/v0/IrisApi"
TAIL = "FLnet/minecraft/client/Camera;Lnet/minecraft/client/renderer/GameRenderer;L"+IRIS+"pipeline/WorldRenderingPipeline;)V"
POSE = "Lcom/mojang/blaze3d/vertex/PoseStack;"
MATRIX = "Lorg/joml/Matrix4fc;"
TERRAIN = "net/countered/terrainslabs/"
OFFSET = TERRAIN+"neoforge/mixin/compat/MixinEmbeddiumBlockRenderer"
OLD_BLOCK = RENDERER.replace("impl/modern/","impl/")


def validate_page(jar, base=NATIVE):
    """The no-op WrapOperation is meaningful ONLY on index 1 in this exact merge algorithm.
    Check both opcodes and what the constant-pool operands mean, not just the ordinal.
    """
    owner = base+PAGE
    page = jar.getclass(owner)
    body = page.need_method("takeFrom","(L"+owner+";)V")
    require(digest(body)=="c06183058576fd1b9e411fb97b166c7be9c4bb24bd50fca2a15898d3b166562a",
            "Unreviewed Colorwheel page merge code")
    refs = sorted((i,m.kind,m.owner,m.name,m.descriptor) for i,m in page.references.items())
    canonical = json.dumps(refs,separators=(",",":")).replace(OLD,NATIVE)
    require(digest(canonical.encode())=="a39212291cdc659601eee49f46d51e794c276f7ad6f22e37e8647bfe8b7ea444",
            "Colorwheel page operand drift")
    cleared = [i for op,i in calls(body) if op==182 and page.references[i]==Member(ATOM,"clear","(I)V",10)]
    require(len(cleared)==3,"Colorwheel clear ordinal changed")
    return len(refs)


def hand_layout(renderer):
    """Only accept the split pair or a single exactly typed Stage route, never both."""
    cls = renderer.getclass(HAND)
    sigs = {key for key in cls.methods if key[0] in ("render","renderSolid","renderTranslucent")}
    trans = {d for n,d in cls.methods if n=="isHandTranslucent"}
    require(len(trans)==1 and trans <= {"(Lnet/minecraft/world/item/ItemStack;)Z",
                                        "(Lnet/minecraft/world/InteractionHand;)Z"},
            "Unexpected Iris hand translucency callback")
    public(renderer,API,"getInstance","()L"+API+";",static=True)
    for m in ("isShaderPackInUse","isRenderingShadowPass"):
        public(renderer,API,m,"()Z")
    if sigs=={(name,"("+MATRIX+TAIL) for name in ("renderSolid","renderTranslucent")}:
        return "stock-split"
    for desc,mode in ((POSE,"bitspose"),(MATRIX,"bitsmatrix")):
        if sigs=={("render","(L"+STAGE+";"+desc+TAIL)}:
            for name in ("SOLID","TRANSLUCENT"):
                public(renderer,STAGE,name,"L"+STAGE+";",field=True,static=True)
            enum = renderer.getclass(STAGE)
            require({name for (name,_),(flags,_) in enum.fields.items() if flags&0x4000}
                    =={"SOLID","TRANSLUCENT"}, "Unrecognized Iris Stage")
            return mode
    raise ValueError("No reviewed Iris hand layout; not disabling hand passes")


def extra_keys(keys,renderer):
    if "bits" not in keys: return []
    mode = hand_layout(renderer)
    return [] if mode=="stock-split" else [mode]


def bits(addon,renderer,dep):
    require(addon.sha==BITS_SHA,"Unknown Bits 'n' Tracks")
    cfg = json.loads(addon.read("bits_n_tracks.mixins.json"))
    require(not cfg.get("plugin") and {"compat.ColorwheelInstancePageMixin","compat.IrisHandRendererMixin"}
            <= set(cfg["client"]),"Unexpected shader hook registration")
    nrefs = validate_page(renderer)
    require(OLD+PAGE+".class" not in renderer.names,"Upstream already supplies the external page; re-review")
    mix = addon.getclass(BITS_HOOK)
    body = mix.need_method("bnt$keepRemainderUpload","(L"+ATOM+";ILcom/llamalad7/mixinextras/injector/wrapoperation/Operation;)V")
    require(body==b"\xb1" and b"takeFrom" in mix.pool and ("L"+ATOM+";clear(I)V").encode() in mix.pool,
            "Unexpected upload handler")
    replacement,n = mix.remap({(OLD+PAGE).replace("/","."):(NATIVE+PAGE).replace("/",".")})
    require(n==1,"Expected exactly one pseudo-target")
    hand = addon.getclass(SPLIT_HOOK)
    require(b"Lorg/spongepowered/asm/mixin/injection/Coerce;" in hand.pool and
            b"isHandTranslucent" in hand.pool, "Stock hand split no longer applies")
    for name,desc in (("begin","(L"+SHADER+"$Pass;)V"),("pass","()L"+SHADER+"$Pass;"),("end","()V")):
        public(addon,SHADER,name,desc,static=True)
    for name in ("SOLID","TRANSLUCENT","NONE"):
        public(addon,SHADER+"$Pass",name,"L"+SHADER+"$Pass;",field=True,static=True)
    route = hand_layout(renderer)
    return {BITS_HOOK+".class":replacement.data, META:addon.read(META)+dep.encode()}, {
        "verified_page_references":nrefs,"clear_ordinal":1,"hand_layout":route,"stock_tool_split":True}


def terrain(addon,renderer,dep):
    require(addon.sha==TERRAIN_SHA,"Unknown Terrain Slabs")
    cfg = json.loads(addon.read("terrain_slabs.neoforge.mixins.json"))
    require({"compat.MixinEmbeddiumBlockRenderer","compat.MixinSodiumBlockRenderer"}<=set(cfg["mixins"]),
            "Unexpected terrain hooks")
    plugin = addon.getclass(cfg["plugin"].replace(".","/"))
    require(b"embeddium" in plugin.pool and b"sodium" in plugin.pool and b"MixinEmbeddiumBlockRenderer" in plugin.pool,
            "Unreviewed Terrain Slabs provider gate")
    mix = addon.getclass(OFFSET)
    desc = "(L"+STATE+";)Z"
    mix.need_call("terrain_slabs$forceHasOffset",desc,
                  Member(TERRAIN+"util/MixinHelper","terrain_slabs$isStateValidOnTop",desc,10))
    mix.need_call("terrain_slabs$forceHasOffset",desc,Member(STATE,"hasOffsetFunction","()Z",10))
    require(b"renderModel" in mix.pool and ("L"+STATE+";hasOffsetFunction()Z").encode() in mix.pool,
            "Unexpected offset redirect")
    # Production always goes through renderer_identity(). The historical namespace is
    # usable only in offline tests; never write an obfuscated handler into the derivative.
    node = renderer.manifest.get("Stonecutter-Node-Project")
    require(node in ("1.21.1-neoforge","1.20.1-forge"),"No offset descriptor for this node")
    anchor = "hasOffsetFunction" if node=="1.21.1-neoforge" else "m_271730_"
    cls = renderer.getclass(RENDERER)
    require([k for k,_ in cls.methods].count("renderModel")==1 and OLD_BLOCK+".class" not in renderer.names,
            "Ambiguous or already adapted terrain route")
    cls.need_call("renderModel",MODEL_ARGS,Member(STATE,anchor,"()Z",10))
    changed,n = mix.remap({OLD_BLOCK:RENDERER})
    require(n==1,"Unexpected terrain class remap")
    return {OFFSET+".class":changed.data, META:addon.read(META)+dep.encode()}, {
        "renderer_anchor":anchor, "redirect_count":1, "stock_offset_fallback":True}


CWB = "dev/kirant/cwb/"
WINDOW = CWB+"FullscreenManager"
MODE = CWB+"FullscreenMode"
BUS = "org/taumc/celeritas/api/"
GROUP = BUS+"OptionGroupConstructionEvent"
BUILD = BUS+"options/structure/OptionGroup$Builder"
PAGES = "org/embeddedt/embeddium/impl/gui/modern/SodiumGameOptionPages"


def cwb(addon,renderer):
    public(addon,WINDOW,"getInstance","()L"+WINDOW+";",static=True)
    public(addon,WINDOW,"getFullscreenMode","()L"+MODE+";")
    public(addon,WINDOW,"setFullscreenMode","(L"+MODE+";)V")
    public(addon,MODE,"translationKey","()Ljava/lang/String;")
    for name in ("OFF","EXCLUSIVE","BORDERLESS","WINDOWED"):
        public(addon,MODE,name,"L"+MODE+";",field=True,static=True)
    require(len([flags for flags,_ in addon.getclass(MODE).fields.values() if flags & 0x4000])==4,
            "CWB mode set changed")
    public(addon,CWB+"CWB","CONFIG","L"+CWB+"CWBConfig;",field=True,static=True)
    public(addon,CWB+"CWBConfig","save","()V")
    for method in ("isWindows","isMacOS"):
        public(addon,CWB+"util/OS",method,"()Z",static=True)
    public(renderer,GROUP,"getOptions","()Ljava/util/List;")
    group = renderer.getclass(BUILD)
    body = group.need_method("build","()L"+BUS+"options/structure/OptionGroup;")
    lifecycle = [(group.references[i].owner,group.references[i].name) for op,i in calls(body)
                 if group.references[i].name in {"post","copyOf"}]
    require(lifecycle==[(BUS+"eventbus/EventHandlerRegistrar","post"),("java/util/List","copyOf")],
            "Celeritas options no longer mutable at this event")
    refs = renderer.getclass(PAGES).references.values()
    options = {s.name for s in refs if s.owner==BUS+"options/structure/StandardOptions$Option"}
    require("FULLSCREEN" in options and not ({"EXCLUSIVE_FULLSCREEN","FULLSCREEN_RESOLUTION"} & options),
            "Re-review extra fullscreen controls before replacing this row")
    return {}, {"row":"minecraft:fullscreen","replacement":"cwb:fullscreen_mode",
                "mode_count":4,"config_owner":"CWB","stock_archive":True}


SEAM = "nl/teamdiopside/seamless/"
SEAMLESS = SEAM+"Seamless"
SEAM_SHA = "1ffa005a46f525a06d2a061c7ffe64232a705e2963d84599a65e1e370fae51c7"
SEAM_CONFIG = "seamless-forge.mixins.json"
GENERAL = BUS+"OptionPageConstructionEvent"
REMI = "com/evandev/remi/integration/sodium/SodiumCompat"
REMI_VERSIONS = {
    "4.9.0":"6dd1c7a56dc71a8abedbf2d3277ee8976ac00c1fe4015c947b81c31bd44b4f4f",
    "4.9.2":"072cf20155b0447d30e8704c66e75cad294fa6209d3267a2bc6c1528564f162e"
}
LEGACY_SPRITE = "me/jellysquid/mods/sodium/client/render/texture/SpriteUtil"
NATIVE_SPRITE = "org/embeddedt/embeddium/api/render/texture/SpriteUtil"
ICON = "(Lnet/minecraft/client/renderer/texture/TextureAtlasSprite;)V"


def seamless(addon,renderer,dep):
    require(addon.sha==SEAM_SHA,"Unknown Seamless binary")
    cfg=json.loads(addon.read(SEAM_CONFIG))
    old="SodiumGameOptionPagesMixin"
    require(cfg["mixins"].count(old)==1 and cfg["client"]==["OptionsMixin"],"Unknown Seamless configuration")
    mix=addon.getclass(SEAM+"forge/mixin/"+old)
    require(b"general" in mix.pool and b"EMBEDDIUM" in mix.pool and
            b"Lme/jellysquid/mods/sodium/client/gui/SodiumGameOptionPages;" in mix.pool,
            "Wrong old settings injection")
    for key,desc in (("fastOption","Lnet/minecraft/client/OptionInstance;"),("modIds","Ljava/util/Set;"),
                     ("FAST_SEAMLESS_TEXT","Lnet/minecraft/network/chat/Component;"),
                     ("FAST_SEAMLESS_TOOLTIP","Lnet/minecraft/network/chat/Component;")):
        public(addon,SEAMLESS,key,desc,field=True,static=True)
    opt = addon.getclass(SEAM+"mixin/OptionsMixin")
    require(b"fastSeamless" in opt.pool and b"optifine" in opt.pool,"Vanilla settings callback changed")
    public(renderer,GENERAL,"addGroup","(L"+BUS+"options/structure/OptionGroup;)V")
    require(b"GENERAL" in renderer.getclass(PAGES).pool,"Celeritas general page missing")
    cfg["mixins"].remove(old)
    return {META:addon.read(META)+dep.encode(),
            SEAM_CONFIG:(json.dumps(cfg,indent=2)+"\n").encode()}, {
            "retired_hook":old,"option":"Seamless.fastOption","storage":"vanilla","stock_rendering":True}


def remi_owner(renderer):
    # If Celeritas still ships the exact public legacy endpoint, do not edit REMI at all.
    return LEGACY_SPRITE if LEGACY_SPRITE+".class" in renderer.names else NATIVE_SPRITE


def remi(addon,renderer,dep):
    require(addon.sha in REMI_VERSIONS.values(),"Unknown Reliable EMI binary")
    compat = addon.getclass(REMI)
    desc = "()Ljava/lang/invoke/MethodHandle;"
    compat.need_call("findMarkSpriteActive",desc,Member(REMI,"findLegacyMarkSpriteActive",desc,10))
    compat.need_method("markSpriteActive",ICON)
    require(LEGACY_SPRITE.replace("/",".").encode() in compat.pool and b"findStatic" in compat.pool,
            "REMI reflective fallback changed")
    owner = remi_owner(renderer)
    public(renderer,owner,"markSpriteActive",ICON,static=True)
    if owner==LEGACY_SPRITE:
        return {},{"stock_archive":True,"active_path":"existing legacy SpriteUtil"}
    changed,n = compat.remap({LEGACY_SPRITE.replace("/","."):NATIVE_SPRITE.replace("/",".")})
    require(n==1,"Unexpected SpriteUtil lookup count")
    return {REMI+".class":changed.data,META:addon.read(META)+dep.encode()}, {
         "active_path":"Celeritas SpriteUtil","changed_lookup_count":n}
