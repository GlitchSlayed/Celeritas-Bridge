# Celeritas Bridge 0.6.0 | What can move, what must wait

**December 19, 2026 · Source preview, not a playable build.** The [official TauMC branch](https://git.taumc.org/embeddedt/celeritas) showed `5925263e72109663e344bcd1b03565bb86b2a548`. Git returned HTTP 403. The reviewed SHA remains distinct in [upstream.json](../upstream.json); the production path stops on any mismatch, not just a changed release number. Both 2.5-dev Forge references are for isolated ABI tests and rejected by the production gate.

## Where to start

1. Run `python3 bridge.py instance 1.21.1-neoforge /path/to/mods.zip` on a **copy**. Read `conflict_paths`, `required_other_providers` and `declared_renderer_conflicts` before looking at profile candidates. Folder inputs work too.
2. `python3 bridge.py targets` lists all 23 fixed version/loader pins. `python3 bridge.py audit 1.21.1-neoforge /path/to/addon.jar` lists direct member references, owners, referring classes and potential mixins. References can be dormant. An exact hash identifies a reviewed candidate, not proof it will run.
3. `python3 bridge.py survey` ranks leads within each supported node, while `python3 bridge.py drift atm10.json /path/to/new/modlist.json` flags new, removed or changed leads without modifying or auto-approving the new index. The [pack report](PACKS.md) covers 14 public inventories, 2,945 records and 139 flagged rows across six nodes. These are not 14 launched clients.
4. After the official source and each affected ABI are reviewed, build a new disposable profile. First use only the renderer and guard, then add one selected integration at a time. Retain the current working pack, data and saves. Do not publish derivatives.

## Hard stop in the two real NeoForge snapshots

The first scan found 237 direct JARs and 399 total including nested dependencies. The second found 238 direct and 419 total. Zero parser errors; 13 and 14 exact registry candidates respectively. The counts include conditional and omission profiles, **not** complete compatibility. No game content or raw instance data is included here.

```text
Bits 'n' Tracks 3.1.0
  requires Sable [1.0.0,2.1.0)
    installed Sable 2.0.6
      bundles Veil 4.3.2, range [4.3.2,)
        declares Embeddium AND Celeritas incompatible
```

Standalone Veil 4.5.2 declares the same conflicts. A loader may select one copy, but deleting the standalone file still leaves the bundled candidate. Neither has a supported route. This is distinct from Veil Sodium Fix 1.0.4, the single pure workaround that may be omitted after its two targets are proven absent. **Do not remove Veil's dependency declarations, strip a nested library or fake renderer IDs.** A credible way forward needs an upstream compatible Sable/Veil pair or an actual Veil port. In the meantime, use a separate disposable profile for the isolated renderer tests, not a real world with missing content.

| NeoForge 1.21.1 stock input | Distinct direct renderer members / owners | Decision |
|---|---:|---|
| Better Block Entities 1.3.4 | 70 / 18 | Hard Sodium `[0.8.12,)`. Port mesh, visibility and render lifecycle before changing discovery. |
| Neo-Voxy 0.5.0-beta.3-espresso.1 | 58 / 22 | Requires Sodium `[0.8.12,0.9)`. Needs a separate renderer/shader compatibility port. |
| Reese's Sodium Options 2.2.9 | 130 / 36 | Exact `[0.8.15+mc1.21.1]` dependency. Preserve search, organization and navigation, not just the mod ID. |
| Sodium Extra 0.9.7 | 86 / 27 | Same exact Sodium requirement. Port options alongside the features those controls drive. |
| Veil 4.5.2 | 73 / 39 | Explicit conflicts, also present in bundled 4.3.2. No automatic rewrite. |
| ImmediatelyFast 1.6.15 / ModernFix 5.28.0 | 0 / 0 each | No direct member links in the inspected namespaces. Retest batching, resource reload and world loading; no speculative edits. |

Counts come from the exact stock JARs pinned in [pack_blockers.py](../tests/pack_blockers.py). They cover direct member references, not all reflection, runtime plugins, transformed code or shader assets. Do not transfer NeoForge evidence to similarly named Fabric releases.

## Implemented NeoForge 1.21.1 source routes

- **Create, Mechanicals, Vanillin.** [Wheel selection](WHEELS.md) checks exact nested coordinates, ranges and hashes, including two identical Flywheel 1.0.6 copies. With Vanillin present the only offered version satisfying all three is Flywheel 1.0.7-49. Vanillin's normal reload and animation tracking stay intact; its provider gate and SpriteUtil bindings are adapted. No second shader backend. Colorwheel Patcher 1.0.5 from ATM10 remains a separate unsupported consumer.
- **Polytone 1.21-5.3.8.** Migrates only the NeoForge visual-offset mixin. The callback uses Celeritas's worker-local view, current state and position, and updates the existing Vec3 only if Polytone actually returns a replacement. The renderer must have one live offset local after offset selection and before its list-clear site. No shader, mesh parser or Veil hook is claimed. With Terrain Slabs, check offset arbitration in a real client.
- **Supplementaries 1.21.1-4.1.4.** Adapts the three Lumisene hooks together: both surface comparisons, ambient occlusion selection and emissivity after color lookup but before packing. The pinned renderer integration floors block light at **8** and preserves skylight; this is not the separate world-light constant. Other fluids retain original lighting. The Moonlight plugin, separate Sodium and unrelated stock hooks remain. ATM10 lists **4.1.7**, not the tested 4.1.4; no automatic reuse.
- **Terrain Slabs 3.1.2.** Moves only the checked Embeddium block-offset redirect to the relocated renderer, preserving the fallback and the mod's provider selection. Tests use the historical obfuscated symbol only as an API fixture. Actual production must have the NeoForge name and signature.
- **Bits 'n' Tracks 3.1.0.** The integrated Colorwheel page merge is checked against the exact stock routine (299 bytes, 32 normalized references and three `clear` calls). Only its existing ordinal-1 remainder-upload hook is retargeted. Separate Iris hand callbacks remain stock; unified-stage renderers get one typed PoseStack or Matrix4fc wrapper with nested-pass restoration in `finally`. No hand path is disabled. 3.0.4 is not assumed equivalent. **Isolated tests only:** production requires the inspected Create, Sable, Bits 'n' Bobs and Aeronautics dependencies; the observed Sable payload blocks the combination.
- **Seamless 2.3.3.** Only Fast Seamless moves to General. It retains the vanilla option and persistence path and respects OptiFine suppression.
- **Reliable EMI 4.9.0 / 4.9.2.** Keeps the original JAR byte-for-byte if the historical public sprite endpoint is available. A missing alias with the exact replacement API permits a one-string reflective fallback retarget plus a bridge dependency. Unknown signatures fail, not silently disable animated sprites.
- **Entity Texture Features 7.2.8 and 7.2.9.** Both [ETF](ETF.md) versions use the actual model route with stock overlay callbacks. [EMF](ENTITY-FPS.md) 3.3.16 remains distinct. The 3.3.15 fixture lacked the expected writer and was rejected.
- **Cubes Without Borders 5.0.0.** Replace only the available, unambiguous Boolean fullscreen option; retain CWB's own four modes, OS logic and config without rewriting its JAR. Duplicated/disabled rows and non-target controls remain untouched. Windows, Linux and macOS transitions need real window-system tests.

## Experimental Fabric candidates

Additive's published SHA-512 pins identify CWB [1.20.1](https://modrinth.com/mod/cubes-without-borders/version/tjtmtBtH) and [1.21.1](https://modrinth.com/mod/cubes-without-borders/version/OXBuueAR), plus EMF 3.3.16 [1.20.1](https://modrinth.com/mod/entity-model-features/version/qMn4Fs8G) and [1.21.1](https://modrinth.com/mod/entity-model-features/version/NZ6CBwrX). The EMF path validates the intermediary consumer, vertex format, 36-byte layout, writer and shader fallback. See [Yarn 1.20.1](https://maven.fabricmc.net/docs/yarn-1.20.1%2Bbuild.10/net/minecraft/client/render/VertexFormats.html) and [1.21.1](https://maven.fabricmc.net/docs/yarn-1.21.1%2Bbuild.3/net/minecraft/client/render/VertexFormats.html). The Fabric checks used **mapped doubles**, not downloaded Fabric add-on binaries. NeoForge archives are explicitly refused on Fabric. No Fabric ETF, BBE or shader compatibility claim.

## Forge 1.20.1: FastChunkGen settings, not world generation

The reported [0.38 build](https://www.curseforge.com/minecraft/mc-mods/fastchunkgen/files/9287548) lost the old JellySquid `OptionPage` UI. The probe also accepts [0.50](https://www.curseforge.com/minecraft/mc-mods/fastchunkgen/files/10241640) for inspection. The [development page](https://raw.githubusercontent.com/shuttheirprayer/FastChunkGen/main/src/main/java/com/misanthropy/fastchunkgen/client/embeddium/FastChunkGenPage.java) and [configuration implementation](https://raw.githubusercontent.com/shuttheirprayer/FastChunkGen/main/src/main/java/com/misanthropy/fastchunkgen/base/common/config/ConfigSystem.java) are a lead, not verified copies of either release. The development branch identified itself as 0.51; that version is not automatically accepted.

```sh
python3 bridge.py fastchunkgen /path/to/stock-fastchunkgen.jar
# Only after reviewing the probe and the official renderer, with a trusted local input:
python3 bridge.py build 1.20.1-forge --fastchunkgen /path/to/stock-fastchunkgen.jar \
  --fastchunkgen-sha256 "$FASTCHUNKGEN_SHA256" --out ../fcg-test
```

A local hash detects drift, not publisher identity. No automatic download or untrusted code execution. The probe checks the guarded legacy registration, event API, config storage, recognized factory calls, controls and defaults. The companion builds only the controls recognized in that local page. It refuses a duplicate legacy provider or unknown schema. FastChunkGen stays byte-identical. Its own save and restart behavior remains in charge. The **35 controls / 8 groups** test used synthetic FastChunkGen classes and a historical Celeritas event bus, not a released FastChunkGen JAR. Confirm page count, saved values after restart, and unchanged generation, I/O and scheduling behavior before considering this ready.

## Forge 1.16.5 and 1.18.2: no speculative event-bus patch

```sh
python3 bridge.py legacy 1.16.5-forge /path/to/current-1.16.5-renderer.jar
python3 bridge.py legacy 1.18.2-forge /path/to/current-1.18.2-renderer.jar
```

The probe decodes compiled class and method annotations and the exact client-setup descriptor. A default FORGE subscriber needs review for an event delivered to the mod bus. See [1.16 lifecycle](https://docs.minecraftforge.net/en/1.16.x/concepts/lifecycle/), [1.18 lifecycle](https://docs.minecraftforge.net/en/1.18.x/concepts/lifecycle/), and the respective [1.16](https://raw.githubusercontent.com/MinecraftForge/MinecraftForge/1.16.x/src/main/java/net/minecraftforge/fml/common/Mod.java) and [1.18](https://raw.githubusercontent.com/MinecraftForge/MinecraftForge/1.18.x/javafmllanguage/src/main/java/net/minecraftforge/fml/common/Mod.java) annotations. Manual registrations or nonmatching classes are unresolved, not a proven bug. Only compiled positive, negative and decoy fixtures were available. Verify actual construction and one client setup on the matching 0.x Flywheel pairs in [PACKS.md](PACKS.md). Never substitute the modern 1.x backend.

## Acceptance boundary

[TESTS.md](TESTS.md) and [recorded output](TEST-OUTPUT.txt) distinguish real archived binaries, isolated Java collaborators and simulated inputs. No current Gradle build, game launch, Mixin application, shader test, performance claim or complete pack certification is implied.
