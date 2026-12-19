"""A fixed registry, not a general-purpose bytecode patch engine or mod ID alias."""
from __future__ import annotations
import json
import hashlib
import re
from dataclasses import dataclass
from .classfile import Refused, Member, require, ClassFile, check_links
from . import modern_hooks as modern, entity_hooks as entity, cap_hook as cap, etf_hook as etf
from .jars import Jar, ID, VERSION, UPSTREAM, TARGETS
from . import pack_hooks as pack, world_hooks as world

CEL = "org/embeddedt/embeddium/"
TAU = "org/taumc/celeritas/"
API = CEL + "api/"
IMPL = CEL + "impl/"
NEW = TAU + "api/"
LEGACY = "me/jellysquid/mods/sodium/client/"
SODIUM = "net/caffeinemc/mods/sodium/"
COO = "com/misanthropy/collections_of_optimizations/"
BRIDGE = "dev/glitchslayed/celeritasbridge/"
Q = IMPL + "model/quad/"
P = IMPL + "modern/render/chunk/compile/pipeline/"
FACING = Q + "properties/ModelQuadFacing"
BLOCK = P + "BlockRenderer"
TINT = API + "world/EmbeddiumBlockAndTintGetter"
COLOR = IMPL + "model/color/ColorProvider"
CONTEXT = P + "BlockRenderContext"
MC = "net/minecraft/"
SPRITE = MC + "client/renderer/texture/TextureAtlasSprite"
MARKERS = (NEW + "OptionPageConstructionEvent", Q + "ModelQuadView")
GET_COLORS = f"(L{CONTEXT};L{COLOR};L{Q}BakedQuadView;)[I"
COLORS = f"(L{TINT};L{MC}core/BlockPos;Ljava/lang/Object;L{Q}ModelQuadView;[I)V"

@dataclass(frozen=True)
class Profile:
    key: str
    target: str
    mod: str
    version: str
    sha: str
    action: str
    rationale: str


PROFILES = [
    Profile("coo", "1.20.1-forge", "collections_of_optimizations", "6.0.14",
        "a34127411399f106a541b3df76789fc29e4283f16c6b09aef32ae4f799289e24", "adapt",
        "Route mesh reuse, vertex writers, Copycats color context and Fast Biome Blend through the reviewed Celeritas API."),
    Profile("cable", "1.20.1-forge", "cable_facades", "2.1.3",
        "2656981a52e8f6cb9df961b17d8b4c14491548e7a2d278b782836cf3b5b31a1b", "adapt",
        "Keep the facade mesh appender and adapt its event bus and lambda descriptors."),
    Profile("sspb", "1.21.1-neoforge", "sspb", "4.1.0",
        "97e208085bce5c42bf3e05f59b72c667cf644ccb97c22ebb5dbd05976c6e377a", "adapt",
        "Keep SSPB settings and vanilla hooks; leave the Sodium-only renderer lighting feature disabled."),
    Profile("copycats","1.21.1-neoforge","copycats","3.0.11+mc.1.21.1-neoforge",
        modern.SHA["copycats"],"adapt",
        "Preserve Copycats multistate tint and face visibility in the Celeritas chunk renderer."),
    Profile("moreculling","1.21.1-neoforge","moreculling","1.0.11",modern.SHA["moreculling"],"adapt",
        "Route world-face culling and leaf quality through MoreCulling and Celeritas. No Sodium UI/item port."),
    Profile("fwa","1.21.1-neoforge","fwa","1.3.10",modern.SHA["fwa"],"adapt",
        "Substitute the invisible model only for actively animated blocks; restore the render context."),
    Profile("emf","1.21.1-neoforge","entity_model_features","3.3.16",entity.EMF_SHA,"adapt",
        "Use Celeritas's verified entity writer and base layout; keep the stock fallback with shaders."),
    Profile("emf","1.20.1-fabric","entity_model_features","3.3.16",
        "ad6690eef07936389fe9ab54eaa2e5cc3979c87eec2500ef06f5001ae942428bd10b75a49ecb1a1295ba3897284cc9ea477aa6f91959c06f0ad6780963c68a2d","adapt",
        "Fabric candidate only: require the exact intermediary writer, 36-byte layout and shader fallback."),
    Profile("emf","1.21.1-fabric","entity_model_features","3.3.16",
        "ac9f286cefa49cc61ba27dfb8784cf3911c9795875990fcc992e96e97d37f235881249f8631ae645a0be54c8ebc6f7d607c5575e74316f2b085cf70e97b9de95","adapt",
        "Fabric candidate only: require the exact intermediary writer, 36-byte layout and shader fallback."),
    Profile("fpscap","1.21.1-neoforge","sodiumfpscapfix","1.0.37",cap.SHA,"adapt",
        "Connect the stock exact FPS cap, persistence and limiter to Celeritas's actual FPS row."),
    Profile("etf","1.21.1-neoforge","entity_texture_features","7.2.9",entity.ETF_SHA,"adapt",
        "Wrap the live full-model route over Celeritas's cuboid writer. Use stock emissive and glint passes once."),
    Profile("etf","1.21.1-neoforge","entity_texture_features","7.2.8",entity.ETF_PRIOR,"adapt",
        "Preserve the ETF 7.2.8 emissive and enchanted calls over the same verified cuboid pipeline."),
    Profile("seamless","1.21.1-neoforge","seamless","2.3.3",pack.SEAM_SHA,"adapt",
        "Move the Fast Seamless control to Celeritas General with its own vanilla option and save path."),
    *[Profile("remi","1.21.1-neoforge","remi",v,h,"adapt",
        "Use REMI's real sprite fallback untouched if present; otherwise repair only its reflective lookup.")
      for v,h in pack.REMI_VERSIONS.items()],
    Profile("bits","1.21.1-neoforge","bits_n_tracks","3.1.0",pack.BITS_SHA,"adapt",
        "Route the remaining-page upload fix to integrated Colorwheel and track Iris hand passes."),
    Profile("polytone","1.21.1-neoforge","polytone","1.21-5.3.8",world.SHA["polytone"],"adapt",
        "Use the existing block modifiers with Celeritas's own slice; no claim about unrelated shader hooks."),
    Profile("supplementaries","1.21.1-neoforge","supplementaries","1.21.1-4.1.4",world.SHA["supplementaries"],"adapt",
        "Retain Lumisene surface continuity, AO selection and emissivity on Celeritas's current fluid route."),
    Profile("terrain","1.21.1-neoforge","terrain_slabs","3.1.2",pack.TERRAIN_SHA,"adapt",
        "Keep Terrain Slabs offset logic on the relocated Celeritas block renderer."),
    Profile("cwb","1.21.1-neoforge","cwb","5.0.0+1.21.0.neoforge",
        "6c687b0415202f054724576cc64e6618cff784f0eb8d98a480286f3de37b7557","retain",
        "Keep stock Cubes Without Borders and replace only Celeritas's Boolean fullscreen row with its four modes."),
    Profile("cwb","1.20.1-fabric","cwb","5.0.0+1.20.0.fabric",
        "9538898ee85a38555dc3027684c109d2ce44e296fde4337ac18ad527e3295f0c786a89d0fdca71e50bc2980d8f9584693599b92a4482ab6afad2e12f4b2f7c66","retain",
        "Keep stock Cubes Without Borders and replace only Celeritas's Boolean fullscreen row with its four modes."),
    Profile("cwb","1.21.1-fabric","cwb","5.0.0+1.21.0.fabric",
        "d03eae76e3e08b022a1a43403e285689661976d548dd32bb53260a1e733f02a1e2ccfbc2eb69ae37560ec1a2e1795cb1fb808c77e9d69fac0c50ddaefe5eb2fb","retain",
        "Keep stock Cubes Without Borders and replace only Celeritas's Boolean fullscreen row with its four modes."),
    Profile("veil-fix", "1.21.1-neoforge", "veilsodiumfix", "1.0.4",
        "8913e5da8f247fc174f2e63dffec874b33e7314146ed30d69b850bde68403c75", "omit-fix",
        "This entire fix-only addon restores two old Sodium injection targets. Neither target exists in Celeritas; omit it before dependency discovery. Veil itself is not certified."),
]

def find_profile(jar, target):
    candidates = [p for p in PROFILES if p.target==target]
    hit = next((p for p in candidates if p.sha==jar.sha),None)
    if hit:
        return hit
    # Packwiz indexes publish SHA-512. Never compare the filename or shortened hash.
    pins = [p for p in candidates if len(p.sha)==128]
    if not pins:
        return None
    sha512 = hashlib.sha512(jar.data).hexdigest()
    return next((p for p in pins if p.sha==sha512),None)


def identify(jar: Jar, target: str):
    require(target in TARGETS, f"Unsupported target {target}")
    profile = find_profile(jar,target)
    require(profile is not None, f"Unknown or altered addon {jar.path.name} ({jar.sha}); leave it untouched.")
    require(profile.target == target, f"{profile.mod} {profile.version} is not reviewed for {target}")
    ids, _ = jar.metadata(target.split("-")[1])
    require(set(ids) == {profile.mod} and ids[profile.mod][1] == profile.version, "Addon identity mismatch")
    if profile.action != "retain":
        jar.unsigned()
    return profile


def renderer_identity(renderer: Jar, target: str):
    require(target in TARGETS, "Unknown target")
    ids, metadata = renderer.metadata(target.split("-")[1])
    require("embeddium" in ids and ids["embeddium"][0] == "Celeritas", "Not the expected Celeritas build")
    require("sodium" not in ids, "Do not combine renderer implementations")
    version = ids["embeddium"][1]
    require(isinstance(version, str) and re.fullmatch(re.escape(UPSTREAM["base"]) + r"(?:[.][0-9]+)?(?:[-+][0-9A-Za-z.+_-]+)?", version),
            f"Wrong Celeritas base: {version}. This project tracks {UPSTREAM['base']} only.")
    require(renderer.manifest.get("Stonecutter-Node-Project") == target, "Stonecutter renderer node mismatch")
    require(renderer.manifest.get("Stonecutter-Node-Version") == target.split("-")[0], "Minecraft version mismatch")
    for owner in MARKERS:
        renderer.getclass(owner)
    return version


def validate_veil_fix(addon, renderer):
    name = "veilsodiumfix.mixins.json"
    cfg = json.loads(addon.read(name))
    root = "dev.shiratori.veilsodiumfix.mixin"
    anchors = {
        "DefaultFluidRendererAnchorMixin": SODIUM + "client/render/chunk/compile/pipeline/DefaultFluidRenderer",
        "ModelQuadViewAnchorMixin": SODIUM + "client/model/quad/ModelQuadView",
    }
    require(cfg["package"] == root and cfg["client"] == list(anchors) and
            not cfg.get("server") and not cfg.get("mixins") and
            cfg.get("plugin") == "dev.shiratori.veilsodiumfix.VeilSodiumFixMixinPlugin", "Veil fix config changed")
    for anchor, target in anchors.items():
        data = addon.getclass(root.replace(".", "/") + "/" + anchor)
        require(f"L{target};".encode() in data.pool, f"Unexpected target in {anchor}")
        require(target + ".class" not in renderer.names, "Old Sodium target is present; refusing to omit fix")
    renderer.getclass(Q + "ModelQuadView").need_method("getTexV", "(I)F")
    renderer.getclass(P + "FluidRenderer")
    return {root + "." + anchor: target.replace("/", ".") for anchor, target in anchors.items()}


def validate_sspb(renderer):
    renderer.getclass(NEW + "OptionPageConstructionEvent").need_method("addGroup", f"(L{NEW}options/structure/OptionGroup;)V")


def metadata_dependency(mod, loader):
    required = 'type = "required"' if loader == "neoforge" else "mandatory = true"
    return (f'\n[[dependencies.{mod}]]\nmodId = "{ID}"\n{required}\n'
            f'versionRange = "[{VERSION}]"\nordering = "NONE"\nside = "CLIENT"\n')


def sspb_edits(addon, renderer):
    validate_sspb(renderer)
    config = "sspb.mixins.json"
    cfg = json.loads(addon.read(config))
    require(cfg["package"] == "rynnavinx.sspb.common.mixin", "SSPB mixin package drift")
    old = ["sodium.SodiumOptionsGUIMixin", "sodium.SmoothLightPipelineMixin"]
    require(cfg["client"][-2:] == old and len(cfg["client"]) == 5, "Unexpected SSPB client mixins")
    for mixin, target in zip(old, ("gui/SodiumOptionsGUI", "model/light/smooth/SmoothLightPipeline")):
        cls = addon.getclass((cfg["package"] + "." + mixin).replace(".", "/"))
        require(("L" + SODIUM + "client/" + target + ";").encode() in cls.pool, "Wrong SSPB mixin target")
    # Replace the settings hook; intentionally do not replace the renderer lighting hook.
    cfg["client"] = cfg["client"][:-2]
    path = "META-INF/neoforge.mods.toml"
    raw = addon.read(path).decode("utf-8")
    marker = '[[dependencies.sspb]]'
    chunks = raw.split(marker)
    require(len(chunks) == 4 and 'modId = "sodium"' in chunks[2] and 'versionRange = "[0.6.0,)"' in chunks[2],
            "SSPB dependency declaration drift")
    # Do not rewrite other dependencies or declare any global Sodium provider.
    new = chunks[0] + marker + chunks[1] + metadata_dependency("sspb", "neoforge") + marker + chunks[3]
    entry = '"sodium:config_api_user" = "rynnavinx.sspb.common.client.options.modern.SSPBConfigBuilder"'
    require(new.count(entry) == 1, "SSPB settings entry changed")
    new = new.replace(entry, "# Options are registered on the real Celeritas event bus by Celeritas Bridge.")
    return {config: (json.dumps(cfg, indent=2) + "\n").encode(), path: new.encode()}


def cable_edits(addon, renderer):
    owner = "com/portingdeadmods/cable_facades/compat/embeddium/EmbeddiumIntegration"
    result, _ = addon.getclass(owner).remap({
        API + "eventbus/EmbeddiumEvent": NEW + "eventbus/EmbeddiumEvent",
        API + "eventbus/EventHandlerRegistrar": NEW + "eventbus/EventHandlerRegistrar",
    })
    check_links(result, renderer.getclass, (CEL, TAU))
    return {owner + ".class": result.data}


MESH = (
    "core/CitadelModelVertices", "core/CubeVertices", "core/EntityMeshReuse$Cache", "core/EntityMeshReuse$Sink",
    "core/FwaFastQuads", "core/GeckoFastCube", "core/LayerModelReplay",
    "mixin/citadel/MixinAdvancedModelBoxFastRender", "mixin/citadel/MixinBasicModelPartFastRender",
    "mixin/copycats/MixinBlockRendererColorContext", "mixin/emf/MixinEmfModelPartFastCompile",
    "mixin/lionfishapi/MixinLionfishModelBoxRender",
)

def coo_edits(addon, renderer):
    renderer.getclass(BLOCK).need_call("getVertexColors", GET_COLORS, Member(COLOR, "getColors", COLORS, 11))
    renderer.getclass(API + "render/texture/SpriteUtil").need_method("markSpriteActive", f"(L{SPRITE};)V")
    renderer.getclass(IMPL + "util/ModelQuadUtil").need_method("mergeBakedLight", "(III)I")
    renderer.getclass(NEW + "OptionPageConstructionEvent").need_method("addGroup", f"(L{NEW}options/structure/OptionGroup;)V")
    edits = {}
    for relative in MESH:
        owner = COO + relative
        changes = {SODIUM + "api/" + leaf: API + leaf for leaf in (
            "math/MatrixHelper", "util/ColorABGR", "util/NormI8", "vertex/attributes/CommonVertexAttribute",
            "vertex/buffer/VertexBufferWriter", "vertex/format/VertexFormatDescription",
            "vertex/format/VertexFormatRegistry", "vertex/format/common/ModelVertex")}
        changes.update({LEGACY + leaf: IMPL + leaf for leaf in (
            "model/ModelCuboidAccessor", "model/quad/ModelQuadView", "render/immediate/model/EntityRenderer",
            "render/immediate/model/ModelCuboid")})
        if relative == "core/EntityMeshReuse$Cache":
            # The owner remains CommonVertexAttribute, but each field VALUE and
            # both format lookup parameters are the Mojang type on Celeritas.
            changes["L" + API + "vertex/attributes/CommonVertexAttribute;"] = "Lcom/mojang/blaze3d/vertex/VertexFormatElement;"
        if relative in ("core/FwaFastQuads", "mixin/copycats/MixinBlockRendererColorContext"):
            changes.update({"getSprite": "celeritas$getSprite", SPRITE: "java/lang/Object"})
        if relative == "core/FwaFastQuads":
            changes.update({LEGACY + "util/ModelQuadUtil": BRIDGE + "coo/QuadBridge",
                            LEGACY + "render/texture/SpriteUtil": BRIDGE + "coo/QuadBridge",
                            "()Lnet/minecraft/core/Direction;": f"()L{FACING};",
                            "(Lorg/joml/Matrix3f;Lnet/minecraft/core/Direction;)I": f"(Lorg/joml/Matrix3f;L{FACING};)I"})
        if relative == "mixin/copycats/MixinBlockRendererColorContext":
            changes.update({LEGACY + "model/color/ColorProvider": COLOR,
                            LEGACY + "world/WorldSlice": TINT,
                            LEGACY + "render/chunk/compile/pipeline/BlockRenderer": BLOCK})
        updated, _ = addon.getclass(owner).remap(changes)
        require(not any(x.encode() in updated.data for x in (LEGACY, SODIUM)), "Unmapped renderer type in " + owner)
        if relative == "mixin/copycats/MixinBlockRendererColorContext":
            require(f"L{COLOR};getColors{COLORS}".encode() in updated.pool and f"L{BLOCK};".encode() in updated.pool,
                    "Copycats color redirect target mismatch")
        check_links(updated, renderer.getclass, (TAU, CEL))
        edits[owner + ".class"] = updated.data
    # Retain the original Dist.CLIENT and ModList guard. Do not modify CoO's own
    # fit/version checks or unconditionally activate its optional integrations.
    entry = COO + "Collections_of_optimizations"
    init, _ = addon.getclass(entry).remap({COO + "core/CoOEmbeddiumOptions": BRIDGE + "coo/CooOptions"})
    require(Member(BRIDGE + "coo/CooOptions", "register", "()V", 10) in init.references.values(), "Missing options call")
    edits[entry + ".class"] = init.data
    edits["META-INF/mods.toml"] = addon.read("META-INF/mods.toml") + metadata_dependency("collections_of_optimizations", "forge").encode()
    return edits


def prepare(profile, addon, renderer):
    require(identify(addon, profile.target) == profile, "Profile tampering")
    if profile.key in world.CONFIGS:
        return world.adapt(profile.key,addon,renderer,metadata_dependency(profile.mod,"neoforge"))
    if profile.key=="cwb":
        return pack.cwb(addon,renderer)
    ports={"bits":pack.bits,"terrain":pack.terrain,"seamless":pack.seamless,"remi":pack.remi}
    if profile.key in ports:
        return ports[profile.key](addon,renderer,metadata_dependency(profile.mod,"neoforge"))
    if profile.key == "veil-fix":
        return {}, {"omitted_anchors": validate_veil_fix(addon, renderer)}
    if profile.key=="emf" and profile.target.endswith("-fabric"):
        return entity.fabric_plan(addon,renderer,profile.target)
    if profile.key in {"emf","fpscap","etf"}:
        adapter = {"emf":entity,"fpscap":cap,"etf":etf}[profile.key]
        return adapter.plan(addon,renderer,metadata_dependency(profile.mod,"neoforge"))
    if profile.key in modern.CONFIGS:
        changes = modern.adapt(profile.key,addon,renderer,metadata_dependency(profile.mod,"neoforge"))
        return changes, {"changed_entries": sorted(changes), "renderer_hooks":modern.GENERATED[profile.key]}
    plans = {"coo": coo_edits, "sspb": sspb_edits, "cable": cable_edits}
    changes = plans[profile.key](addon, renderer)
    return changes, {"changed_entries": sorted(changes)}
