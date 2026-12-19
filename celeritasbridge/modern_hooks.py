"""Exact NeoForge renderer hooks. No external shader shim, alias or blanket skip."""
from __future__ import annotations
import json
from .classfile import Member, require

MC = "net/minecraft/"
IMPL = "org/embeddedt/embeddium/impl/"
API = "org/embeddedt/embeddium/api/"
PIPE = IMPL + "modern/render/chunk/compile/pipeline/"
OCCLUSION = PIPE + "BlockOcclusionCache"
CONTEXT = PIPE + "BlockRenderContext"
RENDERER = PIPE + "BlockRenderer"
QUAD = IMPL + "model/quad/ModelQuadView"
COLOR = IMPL + "model/color/ColorProvider"
TINT = API + "world/EmbeddiumBlockAndTintGetter"
OFFSETTER = IMPL+"util/ModernBlockPosUtil"
LEAVES = IMPL + "mixin/features/options/render_layers/ItemBlockRenderTypesAccessor"
BUFFERS = IMPL + "render/chunk/compile/ChunkBuildBuffers"
STATE = MC + "world/level/block/state/BlockState"
POS = MC + "core/BlockPos"
DIR = MC + "core/Direction"
GETTER = MC + "world/level/BlockGetter"
MODEL = MC + "client/resources/model/BakedModel"
FACE_ARGS = f"L{STATE};L{GETTER};L{POS};L{DIR};"
FACE = "(" + FACE_ARGS + ")Z"
VERTEX = f"(L{CONTEXT};L{COLOR};L{IMPL}model/quad/BakedQuadView;)[I"
COLORS = f"(L{TINT};L{POS};Ljava/lang/Object;L{QUAD};[I)V"
MODEL_ARGS = f"(L{CONTEXT};L{BUFFERS};)V"
CC = "com/copycatsplus/copycats/"
MORE = "ca/fxco/moreculling/"
FWA = "fr/madu59/fwa/"
FWA_HANDLER = f"(L{MODEL};L{MODEL};L{STATE};L{POS};L{POS};)L{MODEL};"
CALLBACK = "Lorg/spongepowered/asm/mixin/injection/callback/CallbackInfoReturnable;"
SHADOW = "net/irisshaders/iris/shadows/ShadowRenderer"

SHA = {
    "copycats": "eab9c71e0cc133c38f1063fc9c892599207240a1f0559ce1e3ecddc4ad7aa759",
    "moreculling": "fbde3e7f2d0489c465c6b9f1642e53b9ef9b07126b505ab0193fa8679f0466e1",
    "fwa": "4a61037c9acdbce7106c7f42c76ff15764bdc782a8b5db11d8995308dd8ea09f",
}

# Exact original configs. Only these entries can be moved to new Celeritas hooks.
CONFIGS = {
    "copycats": ("copycats-common.mixins.json", CC+"mixin/", "mixins",
        {"compat.rubidium.BlockOcclusionCacheMixin": ("BlockOcclusionCache","shouldDrawSide"),
         "compat.rubidium.BlockRendererMixin": ("BlockRenderer","colorizeQuad")}),
    "moreculling": ("moreculling.mixins.json", MORE+"mixin/", "client",
        {"compat.BlockOcclusionCache_sodiumMixin": ("BlockOcclusionCache","shouldDrawSide")}),
    "fwa": ("fwa.mixins.json", FWA+"mixin/", "client",
        {"compat.sodium.BlockRendererMixin": ("BlockRenderer","renderModel")}),
}
GENERATED = {
    "polytone":["polytone.VisualOffset"],
    "supplementaries":["supplementaries.Lumisene"],
    "bitspose": ["bitspose.BitsHand"],
    "bitsmatrix": ["bitsmatrix.BitsHand"],
    "copycats": ["copycats.CopycatFaces","copycats.CopycatTint"],
    "moreculling": ["moreculling.MoreCullingFaces","moreculling.LeafQuality"],
    "fwa": ["fwa.FwaModel"],
    "emf": ["emf.EmfShaderFormatGuard"],
    "fpscap": ["fpscap.NativeFpsOption"],
    "etf": ["etf.EtfPartRender","etf.EtfBufferState","etf.EtfLayerScope"],
}


def hooks(keys):
    return [m for k in sorted(set(keys) & GENERATED.keys()) for m in GENERATED[k]]


def witnesses(keys):
    needed = set()
    for key in keys:
        needed.update({
            "copycats": (OCCLUSION,RENDERER,COLOR,QUAD),
            "moreculling": (OCCLUSION,LEAVES,OFFSETTER),
            "fwa": (RENDERER,CONTEXT,SHADOW)
        }.get(key,()))
    return needed


def public(jar,owner,name,desc,field=False,static=False):
    cls = jar.getclass(owner)
    definitions = cls.fields if field else cls.methods
    flags = definitions.get((name,desc),(0,None))[0]
    require(cls.flags & 1 and flags & 1 and bool(flags & 8)==static,
            f"Missing public API {owner}.{name}{desc}")


def _preflight(key, addon, renderer):
    if key in {"copycats","moreculling"}:
        renderer.getclass(OCCLUSION).need_method("shouldDrawSide",FACE)
    if key=="copycats":
        renderer.getclass(RENDERER).need_call("getVertexColors",VERTEX,
            Member(COLOR,"getColors",COLORS,11))
        public(renderer,QUAD,"celeritas$getSprite","()Ljava/lang/Object;")
        prop = CC+"foundation/copycat/"
        addon.getclass(prop+"ICopycatBlock")
        public(addon,prop+"multistate/MultiStateTextureAtlasSprite","getProperty","()Ljava/lang/String;")
        public(addon,prop+"CopycatExternalContext","getPropertyForBlockColor","()Ljava/lang/String;",static=True)
        public(addon,prop+"CopycatExternalContext","setPropertyForBlockColor","(Ljava/lang/String;)V",static=True)
    elif key=="moreculling":
        occ = renderer.getclass(OCCLUSION)
        flags = occ.fields.get(("cpos",f"L{POS}$MutableBlockPos;"),(0,None))[0]
        require(flags&16 and not flags&8, "Missing renderer worker's mutable culling position")
        offset = f"(L{POS}$MutableBlockPos;L{POS};L{DIR};)L{POS}$MutableBlockPos;"
        occ.need_call("shouldDrawSide",FACE,Member(OFFSETTER,"setWithOffset",offset,10))
        public(renderer,OFFSETTER,"setWithOffset",offset,static=True)
        public(renderer,LEAVES,"celeritas$areLeavesFancy","()Z",static=True)
        public(addon,MORE+"MoreCulling","CONFIG",f"L{MORE}config/MoreCullingConfig;",field=True,static=True)
        public(addon,MORE+"config/MoreCullingConfig","useBlockStateCulling","Z",field=True)
        public(addon,MORE+"api/blockstate/MoreStateCulling","moreculling$canCull","()Z")
        public(addon,MORE+"utils/CullingUtils","shouldDrawSideCulling",f"({FACE_ARGS}L{POS};)Z",static=True)
        public(addon,MORE+"utils/CullingUtils","areLeavesOpaque","()Z",static=True)
    elif key=="fwa":
        renderer.getclass(RENDERER).need_call("renderModel",MODEL_ARGS,
            Member(CONTEXT,"model",f"()L{MODEL};",10))
        public(renderer,CONTEXT,"model",f"(L{MODEL};)L{CONTEXT};")
        public(renderer,CONTEXT,"model",f"()L{MODEL};")
        public(renderer,CONTEXT,"pos",f"()L{POS};")
        public(renderer,CONTEXT,"state",f"()L{STATE};")
        public(addon,FWA+"FancyWorldAnimationsClient","shouldCancelBlockRendering",f"(L{POS};)Z",static=True)
        public(addon,FWA+"rendering/AnimationRenderer","getInvisibleModel",f"(L{MODEL};L{STATE};)L{MODEL};",static=True)
        # Retain FWA's own shadow pass hook; pin the return type and exact argument shape.
        shadow = addon.getclass(FWA+"mixin/compat/iris/ShadowRendererMixin")
        args = [d for n,d in shadow.methods if n=="fwa$renderEntities"]
        require(len(args)==1 and args[0].endswith(CALLBACK+")V"), "FWA shadow mixin changed")
        renderer.getclass(SHADOW).need_method("renderEntities",args[0][:-len(CALLBACK+")V")]+")I")
    else:
        raise AssertionError(key)


def adapt(key, addon, renderer, dependency):
    require(addon.sha==SHA[key], "Unrecognized stock addon")
    addon.unsigned()
    _preflight(key,addon,renderer)
    name,package,group,old = CONFIGS[key]
    cfg = json.loads(addon.read(name))
    require(cfg.get("required") and cfg["package"].replace(".","/")+"/"==package, "Mixin config drift")
    for hook, (owner, injector) in old.items():
        source = addon.getclass(package+hook.replace(".","/"))
        require(cfg[group].count(hook)==1 and injector.encode() in source.pool and
            any(isinstance(s,bytes) and b"sodium" in s and b"/"+owner.encode() in s for s in source.pool),
            "Unexpected original renderer mixin: "+hook)
    cfg[group] = [m for m in cfg[group] if m not in old]
    path = "META-INF/neoforge.mods.toml"
    return {name:(json.dumps(cfg,indent=2,ensure_ascii=False)+"\n").encode(),
            path:addon.read(path)+dependency.encode()}
