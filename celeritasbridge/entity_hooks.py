"""Relocate two exact third-party entity rendering integrations; keep stock fallback paths."""
from __future__ import annotations
from .classfile import Member, require
from .modern_hooks import public, IMPL, API, MC
from .jars import ID,VERSION
import json

EMF_SHA = "6659abb43eb0ffd48c94768844330aa64e0e5794f8d4253db62a9f9bede08156"
ETF_SHA = "d213305d24fe54359a2db913d2abb0fa57c55f5a3a9b25b6173ed3717ac777d6"
ETF_PRIOR = "58992c1165c78bc611e1e1d4d2a38e8f54dd628d2c4dcdedbdab98668476568d"
EMF = "traben/entity_model_features/"
ETF = "traben/entity_texture_features/"
EMF_WRITE = EMF+"models/parts/EMFSodiumVertexWriter"
RENDER = IMPL+"render/immediate/model/EntityRenderer"
FAST_GATE = IMPL+"mixin/features/render/entity/fast_render/ModelPartMixin"
MODERN_WRITER = "net/caffeinemc/mods/sodium/api/vertex/buffer/VertexBufferWriter"
MODERN_ENTITY_VERTEX = "net/caffeinemc/mods/sodium/api/vertex/format/common/EntityVertex"
WRITER = API+"vertex/buffer/VertexBufferWriter"
FORMAT = API+"vertex/format/VertexFormatDescription"
MODEL_VERTEX = API+"vertex/format/common/ModelVertex"
FORMAT_REGISTRY = API+"vertex/format/VertexFormatRegistry"
IRIS_API = "net/irisshaders/iris/api/v0/IrisApi"
MATRIX = "com/mojang/blaze3d/vertex/PoseStack"
CONSUMER = "com/mojang/blaze3d/vertex/VertexConsumer"
MODEL_PART = MC+"client/model/geom/ModelPart"
RENDER_DESC = f"(L{MATRIX};L{WRITER};L{MODEL_PART};III)V"
PUSH = f"(Lorg/lwjgl/system/MemoryStack;JIL{FORMAT};)V"
META = "META-INF/neoforge.mods.toml"

# The pack's shader backend has a different optional layout. Only the base
# 36-byte vanilla stream may use EMF's unmodified writer.
EMF_LAYOUT = {"STRIDE":36,"OFFSET_COLOR":12,"OFFSET_UV":16,"OFFSET_OVERLAY":24,
              "OFFSET_LIGHT":28,"OFFSET_NORMAL":32}
CEL_LAYOUT = {"STRIDE":36,"OFFSET_POSITION":0,"OFFSET_COLOR":12,"OFFSET_TEXTURE":16,
              "OFFSET_OVERLAY":24,"OFFSET_LIGHT":28,"OFFSET_NORMAL":32}


def check_layout(cls, required):
    for name, expected in required.items():
        require(cls.integer_constants.get((name,"I"))==expected,
                f"{cls.name}.{name} is not the expected {expected}")


def _emf(addon,renderer):
    emf = addon.getclass(EMF_WRITE)
    enabled = emf.need_method("isEnabled","()Z")
    # Exact stock method (2 integer returns; no switches or CP-embedded return bytes).
    require(enabled is not None and len(enabled)==36 and enabled[7]==172 and enabled[-1]==172,
            "EMF enable guard no longer has the expected two exits")
    check_layout(emf,EMF_LAYOUT)
    vertex = renderer.getclass(MODEL_VERTEX)
    check_layout(vertex,CEL_LAYOUT)
    public(renderer,MODEL_VERTEX,"FORMAT",f"L{FORMAT};",field=True,static=True)
    node = renderer.manifest.get("Stonecutter-Node-Project","")
    intermediary = node in {"1.20.1-fabric","1.21.1-fabric"}
    consumer = "net/minecraft/class_4588" if intermediary else CONSUMER
    public(renderer,WRITER,"tryOf",f"(L{consumer};)L{WRITER};",static=True)
    public(renderer,WRITER,"push",PUSH)
    public(renderer,IRIS_API,"getInstance",f"()L{IRIS_API};",static=True)
    public(renderer,IRIS_API,"isShaderPackInUse","()Z")
    fmt = "Lnet/minecraft/class_293;" if intermediary else "Lcom/mojang/blaze3d/vertex/VertexFormat;"
    formats = "net/minecraft/class_290" if intermediary else "com/mojang/blaze3d/vertex/DefaultVertexFormat"
    init = vertex.need_method("<clinit>","()V")
    fields = [m for m in vertex.references.values() if m.owner==formats]
    # The Forge 1.20.1 archive uses the SRG name. 1.21.1 NeoForge requires Mojang's name.
    renderer_mc = renderer.manifest.get("Stonecutter-Node-Version","")
    name = "f_85812_" if renderer_mc=="1.20.1" else "NEW_ENTITY"
    if intermediary:
        # Intermediary POSITION_COLOR_TEXTURE_OVERLAY_LIGHT_NORMAL on both Fabric versions.
        name = "field_1580"
    require(init and fields==[Member(formats,name,fmt,9)],
            "Unexpected vertex format source")
    vertex.need_call("<clinit>","()V",Member(FORMAT_REGISTRY,"get",f"({fmt})L{FORMAT};",11))
    bridge = addon.getclass(EMF_WRITE+"$Bridge")
    edits = {MODERN_WRITER.replace("/","."): WRITER.replace("/","."),
             MODERN_ENTITY_VERTEX.replace("/","."): MODEL_VERTEX.replace("/",".")}
    require(all(value.encode() in bridge.pool for value in edits), "Unexpected EMF reflective bridge")
    require(consumer.encode() in bridge.pool and b"tryOf" in bridge.pool and b"push" in bridge.pool,
            "EMF uses another writer or mapping namespace")
    fixed,n = bridge.remap(edits)
    require(n==2 and all(v.encode() in fixed.pool for v in edits.values()), "EMF remap drift")
    return {fixed.name+".class":fixed.data},{"layout":CEL_LAYOUT,"shader_policy":"stock fallback with shaders"}


def etf_renderer_entry(renderer):
    """Check that the target is not merely a dead compatibility class."""
    c = renderer.getclass(FAST_GATE)
    return {r for r in c.references.values() if r.owner==RENDER and r.name=="render"} == {
        Member(RENDER,"render",RENDER_DESC,10)
    }


def plan(addon,renderer,dependency):
    require(addon.sha==EMF_SHA,"Unknown entity addon")
    addon.unsigned()
    changed, notes = _emf(addon,renderer)
    changed[META] = addon.read(META)+dependency.encode()
    notes["changed_entries"] = sorted(changed)
    return changed,notes


def witnesses(keys):
    return {MODEL_VERTEX,WRITER,FORMAT_REGISTRY,IRIS_API} if "emf" in keys else set()


def fabric_plan(addon,renderer,target):
    """Called only via prepare(), after exact publisher artifact SHA-512 and identity checks."""
    require(renderer.manifest.get("Stonecutter-Node-Project")==target and target in
            {"1.20.1-fabric","1.21.1-fabric"}, "Wrong Fabric renderer")
    addon.unsigned()
    _,metadata=addon.metadata("fabric")
    require(not ({"sodium","rubidium",ID} & metadata.get("depends",{}).keys()) and
            not ({"embeddium","celeritas"} & metadata.get("breaks",{}).keys()),
            "Review the Fabric dependency graph before adapting EMF")
    changed,notes = _emf(addon,renderer)
    metadata.setdefault("depends",{})[ID]="="+VERSION
    changed["fabric.mod.json"]=(json.dumps(metadata,indent=2,ensure_ascii=False)+"\n").encode()
    notes.update(changed_entries=sorted(changed),namespace="Fabric intermediary")
    return changed,notes
