"""Visual offsets and Lumisene. Never remove a stock hook without its typed replacement."""
from __future__ import annotations
import json
from struct import unpack_from
from .classfile import Member, require, instructions
from . import modern_hooks as m

BASE="net/mehvahdjukaar/"
POLY=BASE+"polytone/"
SUPP=BASE+"supplementaries/"
MANAGER=POLY+"content/block/BlockPropertiesManager"
MOD_FLUIDS=SUPP+"reg/ModFluids"
VEC=m.MC+"world/phys/Vec3"
FLUID=m.MC+"world/level/material/Fluid"
STATE=FLUID+"State"
TINT=m.MC+"world/level/BlockAndTintGetter"
RENDER=m.PIPE+"FluidRenderer"
LIGHT=m.IMPL+"model/light/"
QUAD=LIGHT+"data/QuadLightData"
MODE=LIGHT+"LightMode"
FACING=m.IMPL+"model/quad/properties/ModelQuadFacing"
COLOR=m.IMPL+"render/chunk/ChunkColorWriter"
HEIGHT=f"(L{TINT};L{FLUID};L{m.POS};L{m.DIR};)F"
UPDATE=(f"(L{m.QUAD};L{m.TINT};L{m.POS};L{LIGHT}LightPipeline;L{FACING};"
        f"FL{m.COLOR};L{STATE};Z)V")
GET_LIGHT=f"(L{MODE};)L{LIGHT}LightPipeline;"
OFFSET=f"(L{m.GETTER};L{m.POS};)L{VEC};"
POLY_ARG=f"(L{m.STATE};L{m.GETTER};L{m.POS};)L{VEC};"
CONFIGS={
    "polytone":("polytone.mixins.json",POLY+"mixins/neoforge/","compat.SodiumBlockRendererMixin"),
    "supplementaries":("supplementaries.mixins.json",SUPP+"mixins/neoforge/","compat.CompatEmbFluidRendererMixin"),
}
SHA={
    "polytone":"7c78b6f425d84a85dc1dcdc6d2d00073fbe16f9de0217325467d9d218a5cd96d",
    "supplementaries":"04bf0c80070fdcafd4dfc2f8a259d32ec7abc7c31b7667e00d01d67e77d5c7f0",
}


def sites(cls,method,member,count=1):
    code=cls.need_method(*method)
    matches=[pos for pos,op in instructions(code) if op in (182,183,184,185) and
             cls.references[unpack_from(">H",code,pos+1)[0]]==member]
    require(len(matches)==count, "Changed invocation count: "+member.owner+"."+member.name)
    return matches[0]


def local(cls,method,pos,owner):
    live={slot for lo,hi,slot,kind in cls.local_ranges.get(method,())
          if lo<=pos<hi and kind=="L"+owner+";"}
    require(len(live)==1,"No unique live "+owner+" at injection site; stripped or changed local table")


def aliases(renderer):
    # These aliases are used only by offline historical fixtures. renderer_identity()
    # in staging requires the actual selected production node.
    node=renderer.manifest.get("Stonecutter-Node-Project")
    require(node in ("1.21.1-neoforge","1.20.1-forge"),"Unreviewed renderer namespace")
    return node=="1.20.1-forge"


def polytone(addon,renderer,stock):
    old=m.RENDERER.replace("impl/modern/","impl/")
    require(old+".class" not in renderer.names and ("L"+old+";").encode() in stock.pool,
            "Already present or wrong offset target")
    require(b"Ljava/util/List;clear()V" in stock.pool and b"polytone$modifyVisualOffset" in stock.pool,
            "Changed offset injection site")
    m.public(addon,POLY+"Polytone","BLOCK_MODIFIERS","L"+MANAGER+";",field=True,static=True)
    m.public(addon,MANAGER,"maybeModifyOffset",POLY_ARG)
    require(Member(MANAGER,"maybeModifyOffset",POLY_ARG,10) in stock.references.values(),
            "Changed Polytone offset semantics")
    require(TINT in renderer.getclass(m.TINT).interfaces,"Slice no longer supplies a BlockGetter")
    for n,c in (("state",m.STATE),("pos",m.POS),("localSlice",m.TINT)):
        m.public(renderer,m.CONTEXT,n,"()L"+c+";")
    block=renderer.getclass(m.RENDERER)
    method=("renderModel",m.MODEL_ARGS)
    offset=sites(block,method,Member(m.STATE,"m_60824_" if aliases(renderer) else "getOffset",OFFSET,10))
    clear=sites(block,method,Member("java/util/List","clear","()V",11))
    require(offset<clear,"Offset no longer computed before custom renderer selection")
    local(block,method,clear,VEC)
    return {"live_offset":True,"scope":"NeoForge block translation only; no shader parser, mesh or Veil port"}


def supplementaries(addon,renderer,stock):
    old=RENDER.replace("impl/modern/","impl/")
    require(old+".class" not in renderer.names and old.replace("/",".").encode() in stock.pool
            and ("L"+old+";").encode() in stock.pool,"Already present or wrong fluid target")
    require(all(("supplementaries$modifyLumisene"+x).encode() in stock.pool
                for x in ("Height","Emissivity","Light")),"Lumisene hook set drift")
    m.public(addon,MOD_FLUIDS,"LUMISENE_FLUID","Ljava/util/function/Supplier;",field=True,static=True)
    require(addon.getclass(SUPP+"common/fluids/FiniteFluid").super_name==FLUID,"Fluid class drift")
    fluid=renderer.getclass(RENDER)
    require(fluid.fields.get(("quadLightData","L"+QUAD+";"),(0,None))[0]==18,
            "Expected private final renderer-owned quad light field")
    for n,d in (("lm","[I"),("br","[F")):m.public(renderer,QUAD,n,d,field=True)
    for n in ("FLAT","SMOOTH"):m.public(renderer,MODE,n,"L"+MODE+";",field=True,static=True)
    sites(fluid,("fluidHeight",HEIGHT),
          Member(FLUID,"m_6212_" if aliases(renderer) else "isSame","(L"+FLUID+";)Z",10),2)
    render=("render",m.MODEL_ARGS)
    lighter=sites(fluid,render,Member(LIGHT+"LightPipelineProvider","getLighter",GET_LIGHT,10))
    local(fluid,render,lighter,FLUID)
    quad=("updateQuad",UPDATE)
    calc=sites(fluid,quad,Member(LIGHT+"LightPipeline","calculate",
        f"(L{m.QUAD};IIIL{QUAD};L{FACING};L{FACING};ZZ)V",11))
    colors=sites(fluid,quad,Member(m.COLOR,"getColors",m.COLORS,11))
    write=sites(fluid,quad,Member(COLOR,"writeColor","(IF)I",10))
    require(calc<colors<write, "Lumisene must update after light evaluation but before color packing")
    return {"height_sites":2,"ao_mode":True,"block_light_floor":8,"sky_preserved":True,
            "scope":"Lumisene only; Sodium-specific and unrelated stock hooks untouched"}


def adapt(key,addon,renderer,dep):
    require(addon.sha==SHA[key],"Unknown world-rendering input")
    addon.unsigned()
    name,package,target=CONFIGS[key]
    cfg=json.loads(addon.read(name))
    require(cfg.get("required") and cfg["package"].replace(".","/")+"/"==package and
            cfg["client"].count(target)==1,"Unreviewed world-rendering mixin configuration")
    if key=="supplementaries":
        require(cfg.get("plugin")=="net.mehvahdjukaar.supplementaries.mixins.MixinPlugin" and
                "compat.CompatSodiumFluidRendererMixin" in cfg["client"],"Missing optional dependency gate")
    hook=addon.getclass(package+target.replace(".","/"))
    plan={"polytone":polytone,"supplementaries":supplementaries}[key](addon,renderer,hook)
    cfg["client"].remove(target)
    path="META-INF/neoforge.mods.toml"
    return {name:(json.dumps(cfg,indent=2)+"\n").encode(),path:addon.read(path)+dep.encode()}, {
        "retired_hook":target, "renderer_hooks":m.GENERATED[key], **plan}
