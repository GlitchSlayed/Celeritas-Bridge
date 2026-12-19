# Celeritas Bridge
**A separate Stonecutter compatibility mod for Celeritas. Source preview 0.6.0.**

Mod ID: `celeritasbridge`. This companion is separate from the Celeritas renderer. When updating this preview, regenerate the staged addon copies with the matching companion rather than mixing builds.

Keep the feature. Replace its renderer-specific integration. Omit a workaround only when its exact bug and targets are absent. Never register a fake Sodium or Embeddium installation.

**This is not a universal drop-in shim or a tested release.** It uses a small client mod and a local pre-launch preparation step. A required dependency is checked *before* a normal mod constructor can intervene. Mixin's standard plugin controls its own config, not a neighboring mod's. Celeritas Bridge therefore stages exact, reviewed addon copies before discovery, with the matching client hooks. It never edits originals, installs into a live instance, or publishes someone else's JAR.

## What changed

[0.6 integration notes](docs/INTEGRATIONS-0.6.md) | [14 edition inventories](docs/PACKS.md) | [Verification](docs/TESTS.md)

**Source only.** The latest [official branch](https://git.taumc.org/embeddedt/celeritas) observed was `5925263e72`. Direct Git fetch returned HTTP 403, so the production gate rejects a stale build. Read-only pack checks and the offline suite work independently. There is no verified current client JAR.

**Check nested conflicts first:** Bits 'n' Tracks 3.1.0 requires Sable. Sable 2.0.6 contains Veil 4.3.2, which declares both Embeddium and Celeritas incompatible. Removing a separate Veil 4.5.2 does not remove the bundled copy. Neither that pack nor All the Mods 10 with external Colorwheel Patcher is a supported drop-in replacement.

## Flywheel and Colorwheel

Use **one** shader backend. Celeritas integrated its own Colorwheel-derived implementation. The optional NeoForge 1.21.1 handoff checks real Flywheel APIs and renderer assets and keeps the separate Colorwheel JAR out of a **new** test profile only. It does not install a fake Colorwheel mod. Do not mix the old and new bridge or derivative JARs.

    python3 bridge.py inventory 1.21.1-neoforge /path/to/disposable/mods
    python3 bridge.py wheels 1.21.1-neoforge /path/to/disposable/mods
    python3 bridge.py build 1.21.1-neoforge --wheel-mods /path/to/disposable/mods --out ../wheel-test

The first two commands are read-only. The third needs a working official source build. It stages only the selected renderer, bridge and reviewed inputs, **not** a complete pack. See the [native wheel guide](docs/WHEELS.md) and [14-edition findings](docs/PACKS.md).

## Additional renderer hooks

The [NeoForge adapter guide](docs/ADAPTERS.md) identifies the exact builds of Copycats+, MoreCulling, and Fancy World Animations. None require a fake Sodium ID. The [ETF adapter](docs/ETF.md) preserves stock emissive and glint callbacks around the live ModelPart render route. [EMF and FPS cap adapters](docs/ENTITY-FPS.md) add a guarded vertex path and avoid the 260-FPS options ceiling. MoreCulling world face/leaf behavior is separate from its Sodium item-renderer hook and Sodium settings screen.

## Coverage

23 version/loader-specific hash entries, **not** 23 compatible mods. Native wheels and the optional locally pinned FastChunkGen probe are separate. "Candidate" means the route exists in source, not a successful game launch.

| Minecraft | Loader | Scope in this preview |
|---|---|---|
| 1.16.5 | Forge | Guard, inventory and Flywheel lifecycle probe only. No 0.2.x renderer port. |
| 1.18.2 | Forge | Guard, inventory and Flywheel lifecycle probe only. No 0.6.x renderer port. |
| 1.20.1 | Forge | Collections of Optimizations 6.0.14, Cable Facades 2.1.3. Experimental FastChunkGen settings only, subject to structural inspection. |
| 1.20.1 | Fabric | Cubes Without Borders 5.0.0 and Entity Model Features 3.3.16 candidates. Published pins and mapped doubles only. |
| 1.21.1 | Fabric | Cubes Without Borders 5.0.0 and Entity Model Features 3.3.16 candidates. Published pins and mapped doubles only. |
| 1.21.1 | NeoForge | SSPB 4.1.0 settings, Veil Sodium Fix 1.0.4 omission, Copycats+ 3.0.11, MoreCulling 1.0.11 world, FWA 1.3.10, EMF 3.3.16, ETF 7.2.8 and 7.2.9, FPS Cap Fix 1.0.37, Seamless 2.3.3, REMI 4.9.0 and 4.9.2, CWB 5.0.0, Terrain Slabs 3.1.2, Polytone 5.3.8 block offsets, Supplementaries 4.1.4 Lumisene. Bits 'n' Tracks 3.1.0 hooks isolated; current Sable combination blocked. Optional integrated Flywheel route for exact Create, Mechanicals and Vanillin hosts. |

These are the six [upstream build nodes](https://git.taumc.org/embeddedt/celeritas/src/branch/stonecutter/settings.gradle.kts) for the requested releases. No Fabric 1.16.5 or 1.18.2, NeoForge 1.20.1, or Forge 1.21.1 node is assumed. A node without an addon profile **does not make incompatible addons work**. Submit exact stock JARs for those nodes when adding profiles.

**Source target:** [official Celeritas, stonecutter](https://git.taumc.org/embeddedt/celeritas), [22de326e5411c9a74a48179822a5b591c2efaec2](https://git.taumc.org/embeddedt/celeritas/commit/22de326e5411c9a74a48179822a5b591c2efaec2), reviewed 2026-12-19, base 2.6. The official branch now shows a newer, unreviewed commit. The build intentionally remains blocked pending review; see [the upstream note](docs/ADAPTERS.md). Upstream says it distributes source, not production JARs. The build checks live HEAD, compiles that official tree, checks the generated loader metadata and ABI, then checks HEAD once more. New HEAD, network failure, wrong version, missing symbol, altered addon or changed target: **stop**. No fallback to a mirror or old build. A new upstream commit must be reviewed and re-pinned.

## Start with the read-only audit

Python 3.11+; no package installation, network, or game launch. Commands below use a POSIX shell. On Windows use `py -3.11` or a newer Python instead of `python3`.

```sh
python3 bridge.py targets
python3 bridge.py survey
python3 bridge.py drift atm10.json /path/to/updated/modlist.json
python3 bridge.py instance 1.21.1-neoforge /path/to/mods.zip
python3 bridge.py legacy 1.18.2-forge /path/to/official-celeritas-1.18.2.jar
python3 bridge.py fastchunkgen /path/to/stock-fastchunkgen.jar
python3 bridge.py audit 1.20.1-forge /path/to/collections_of_optimizations-6.0.14-all.jar
python3 bridge.py audit 1.21.1-neoforge /path/to/sodium-shadowy-path-blocks-neoforge-4.1.0.jar
```

Pass an optional `--renderer /path/to/current.jar` for direct member comparisons. An audit lists renderer dependencies and class references, including dormant code. It cannot certify behavior, determine whether every mixin actually runs, or prove compatibility from a lack of missing symbols. Exit 0 = recognized candidates, 2 = one or more untouched/unreviewed addons, 1 = refused/error. Audit accepts files, not entire packs or folders.

## Build a private test profile

Requires a JDK 25 toolchain for upstream Gradle, Git, Python 3.11+, network access to the official project and its plugin/Maven/Minecraft dependencies, and enough disk space to build Minecraft. Review the pinned third-party source and wrapper before running. Use stock inputs matching [the fixture list](docs/TESTS.md), **not** previously patched variants. Do not run two builds from the same checkout concurrently.

```sh
python3 bridge.py latest
python3 bridge.py build 1.20.1-forge \
  /path/to/collections_of_optimizations-6.0.14-all.jar \
  /path/to/cable_facades-1.20.1-Forge-2.1.3.jar \
  --out ../celeritasbridge-forge-test

python3 bridge.py build 1.21.1-neoforge \
  /path/to/sodium-shadowy-path-blocks-neoforge-4.1.0.jar \
  --out ../celeritasbridge-neo-test
```

Each command selects only the addons supplied. A node-only command such as `python3 bridge.py build 1.16.5-forge --out ../guard-116` builds Celeritas and a renderer consistency check without an addon adapter. It is a build smoke check, not an addon port.

1. Use a **new** output directory. Do not point this at your existing instance. Read `report.json` for hashes, included copies, omitted fixes, and the exact Git commit.
2. In a disposable **client** instance, install the produced renderer, companion and staged copies together. Supply the addons' other normal dependencies separately. Keep the original profile unchanged. Never install the original and adapted copy together, and do not combine standalone Sodium, Embeddium or Iris with this renderer.
3. To review Veil Sodium Fix, add its exact JAR to the NeoForge command. It is a pure workaround: when both Sodium-only targets are absent and the Celeritas equivalents exist, no copy is staged. Do not bring the original fix along. **This does not port Veil.** Veil 4.5.2 explicitly declares both Celeritas and Embeddium incompatible. Leave that combination out; do not erase the conflict.
4. Follow [the client test plan](docs/TESTS.md) before using a real world. To roll back, discard the new profile and use the originals. No modification of your live mods folder or uploader is built in.

## How the adaptations work

- **CoO:** Keep the complete mixin list, including the mesh-reuse hooks. Migrate the vertex writer, field types, vertex-format element descriptors, cube rendering, quad normals, light/sprite handling and Copycats tint redirect. The existing guarded Fast Biome Blend registration now calls a Celeritas quality-page listener that writes CoO's own config. CoO's own fit/version checks still decide whether its optional modules activate. Its legacy Embeddium-specific shader-source cache, overdraw probe and air-section optimization have **not** been independently ported or force-enabled.
- **Cable Facades:** Retain facade geometry and the mesh appender. Change only the event-bus types in the reviewed integration class, including the lambda binding. No unrelated mixin or texture changes.
- **Sodium Shadowy Path Blocks (SSPB):** Settings-only Celeritas bridge. The exact derivative keeps the original vanilla hooks, preserves the three settings and saves them using SSPB's own config. Both Sodium renderer integrations are removed; the Celeritas lighting candidate is not shipped or registered. Settings do not restore that renderer feature.
- **Veil Sodium Fix:** The two 1.0.4 anchor mixins repair a particular Sodium method rename. Neither targeted class exists in the inspected Celeritas layout. The stage requires evidence of both absent targets, Celeritas's own fluid renderer and its unprefixed quad accessor. The whole workaround-only input is omitted, never silently turned into a fake dependency.
- **Other named integrations:** see [the 0.6 eligibility and test notes](docs/INTEGRATIONS-0.6.md).
- **Unreviewed rewrites:** report and refuse. There is no name-substring kill switch, arbitrary mixin blacklist, disabled required-injection check, broad remapping of unknown JARs, or global dependency override.

The [design and source references](docs/DESIGN.md) document the timing constraints and extension process. [Verification notes](docs/TESTS.md) distinguish the archived API regression checks from the unrun current build.
