"""Verify ETF's live ModelPart boundary and preserve the upstream overlay callbacks."""
from __future__ import annotations
import json
from .classfile import require, Member, calls
from .modern_hooks import public
from .entity_hooks import (
    ETF, ETF_SHA, ETF_PRIOR, META, WRITER, PUSH, MODEL_PART,
    MATRIX, CONSUMER, RENDER, etf_renderer_entry,
)

STOCK_CONFIG = "entity_texture_features.mixins.json"
STOCK_PART = ETF+"mixin/mixins/MixinModelPart"
UTIL = ETF+"utils/ETFUtils2"
STATE = ETF+"features/state/ETFState"
VC = ETF+"utils/ETFVertexConsumer"
TEX = ETF+"features/texture_handlers/ETFTexture"
PROVIDER = ETF+"utils/URenderTypeToVertexConsumer"
CB = UTIL+"$RenderMethodForOverlay"
RENDER_TYPE = "net/minecraft/client/renderer/RenderType"
POSE = f"L{MATRIX}$Pose;"
VERTEX = f"L{CONSUMER};"
PART_RENDER = f"render(L{MATRIX};{VERTEX}III)V"
EARLY = "org/embeddedt/embeddium/impl/mixin/features/render/entity/fast_render/ModelPartMixin_Early"
CUBOID = "org/embeddedt/embeddium/impl/render/immediate/model/ModelCuboid"
LEGACY = "me/jellysquid/mods/sodium/client/render/immediate/model/EntityRenderer"
FAST = f"({POSE}L{WRITER};L{CUBOID};III)V"
GET_BUFFER = f"(L{RENDER_TYPE};){VERTEX}"
HOOKS = ["etf.EtfPartRender","etf.EtfBufferState","etf.EtfLayerScope"]


def _renderer_route(renderer):
    # The same ModelPart compile boundary is used on the historical and modern
    # nodes. The old signature below is permitted only by an offline ABI check;
    # the global release gate separately requires a current 1.21.1 NeoForge JAR.
    node = renderer.manifest.get("Stonecutter-Node-Project","")
    if node=="1.21.1-neoforge":
        name,desc = "compile",f"({POSE}{VERTEX}III)V"
        cube_name = "compile"
    else:
        require(node=="1.20.1-forge","ETF compile route not reviewed for this node")
        name,desc = "m_104290_",f"({POSE}{VERTEX}IIFFFF)V"
        cube_name = "m_171332_"
    require(not etf_renderer_entry(renderer) and LEGACY+".class" not in renderer.names,
            "Unexpected competing full-model render route")
    early = renderer.getclass(EARLY)
    require(("L"+MODEL_PART+";").encode() in early.pool and
            b"Lorg/spongepowered/asm/mixin/Overwrite;" in early.pool, "Missing ModelPart compile overwrite")
    early.need_call(name,desc,Member(WRITER,"tryOf",f"({VERTEX})L{WRITER};",11))
    early.need_call(name,desc,Member(RENDER,"renderCuboidFast",FAST,10))
    early.need_call(name,desc,Member(MODEL_PART+"$Cube",cube_name,desc,10))
    public(renderer,RENDER,"renderCuboidFast",FAST,static=True)
    renderer.getclass(RENDER).need_call("renderCuboidFast",FAST,Member(WRITER,"push",PUSH,11))
    return {"model_boundary":PART_RENDER,"low_level_writer":"ModelPart.compile -> EntityRenderer.renderCuboidFast",
            "vanilla_cube_fallback":True,"legacy_full_model_path":False}


def _stock_contract(addon):
    cfg = json.loads(addon.read(STOCK_CONFIG))
    require(cfg["required"] and cfg["package"]==ETF.replace("/",".")+"mixin.mixins" and
            cfg["plugin"]==ETF.replace("/",".")+"mixin.Plugin" and
            cfg["client"].count("MixinModelPart")==1 and
            cfg["client"].count("mods.sodium.MixinModelPartSodium")==1, "Unexpected stock ETF config")
    stock = addon.getclass(STOCK_PART)
    require(PART_RENDER.encode() in stock.pool and b"HEAD" in stock.pool and b"RETURN" in stock.pool and
            b"Lorg/spongepowered/asm/mixin/injection/ModifyVariable;" in stock.pool and
            b"Lorg/spongepowered/asm/mixin/injection/Inject;" in stock.pool,
            "ETF full-part render hooks changed")
    require("public com.mojang.blaze3d.vertex.BufferBuilder building" in
            addon.read("META-INF/accesstransformer.cfg").decode().splitlines(), "BufferBuilder contract changed")
    public(addon,STATE,"currentModelPartDepth","I",field=True,static=True)
    for method in ("isStateActive","isIsInSpecialRenderOverlayPhase"):
        public(addon,STATE,method,"()Z",static=True)
    public(addon,STATE,"popRenderLayerModifyState","()V",static=True)
    for method,typ in (("etf$getProvider",PROVIDER),("etf$getRenderLayer",RENDER_TYPE),("etf$getETFTexture",TEX)):
        public(addon,VC,method,f"()L{typ};")
    for method in ("isEmissive","isEnchanted"):
        public(addon,TEX,method,"()Z")
    public(addon,PROVIDER,"getBuffer",GET_BUFFER)
    public(addon,CB,"render",f"({VERTEX}I)V")
    util = addon.getclass(UTIL)
    for mode,extra in (("renderEmissive",""),("renderEnchanted","I")):
        desc = f"(L{TEX};L{PROVIDER};{extra}L{CB};)Z"
        public(addon,UTIL,mode,desc,static=True)
        body = util.need_method(mode,desc)
        ordered = [util.references.get(i) for _, i in calls(body)]
        selection = (Member(PROVIDER,"getBuffer",GET_BUFFER,10) if mode=="renderEmissive" else
            Member("net/minecraft/client/renderer/entity/ItemRenderer","getArmorFoilBuffer",
            f"(Lnet/minecraft/client/renderer/MultiBufferSource;L{RENDER_TYPE};Z){VERTEX}",10))
        fixed = [Member(STATE,"pushRenderLayerModifyState","(Z)V",10), selection,
                 Member(STATE,"popRenderLayerModifyState","()V",10),
                 Member(STATE,"startSpecialRenderOverlayPhase","()V",10),
                 Member(CB,"render",f"({VERTEX}I)V",11)]
        require(all(ordered.count(anchor)==1 for anchor in fixed) and
                [ordered.index(a) for a in fixed]==sorted(ordered.index(a) for a in fixed),
                f"{mode}: stock buffer scope changed")
        require(ordered.count(Member(STATE,"endSpecialRenderOverlayPhase","()V",10))==2,
                f"{mode}: stock overlay-phase cleanup changed")
    return cfg


def plan(addon, renderer, dependency):
    require(addon.sha in {ETF_SHA,ETF_PRIOR},"Wrong ETF build")
    addon.unsigned()
    cfg = _stock_contract(addon)
    notes = _renderer_route(renderer)
    # Replace just the three injections in this class. All other shadow,
    # random-texture, first-person, particle and living-entity hooks stay put.
    cfg["client"].remove("MixinModelPart")
    changes = {STOCK_CONFIG:(json.dumps(cfg,ensure_ascii=False,indent=2)+"\n").encode(),
               META:addon.read(META)+dependency.encode()}
    return changes, {**notes,"changed_entries":sorted(changes),
                     "replacement":list(HOOKS),"overlay_callbacks":["renderEmissive","renderEnchanted"]}


def witnesses(keys):
    return {EARLY,WRITER,RENDER} if "etf" in keys else set()
