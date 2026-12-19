# Verification and manual acceptance

## What was actually run

- Python 3 and OpenJDK 21. The [saved output](TEST-OUTPUT.txt) records 34 passing offline policy, pack and format tests, including a positive SSPB settings-only template and absence of its renderer mixin. Template tests do not start any loader.
- Two real archived **Forge 1.20.1 Celeritas 2.5.0-dev** binaries were used strictly as historical API references. Both are rejected by the current production gate. No fallback to either is implemented.
- The guard, CoO quality-page and quad adapters, and SSPB settings adapter compiled against real stock addon classes and historical Celeritas APIs. Java checked 65,536 CoO light merges through the historical renderer helper per reference. No SSPB renderer code was included or tested.
- For both references, static resolution checked 48 distinct CoO renderer/bridge symbols and seven Cable Facades symbols. The CoO mixin list stayed identical; copies were deterministic, and unchanged entries were byte compared. SSPB checks verify retention of three original hooks and removal of both Sodium integrations; the Veil Sodium Fix omission still requires exactly two anchors.
- Current renderer source references are listed in [DESIGN.md](DESIGN.md).
- A separate stock Veil 4.5.2 audit showed explicit Celeritas and Embeddium conflicts. No Veil mod was rewritten. No performance or game-stability claim follows from these tests.

**Not run:** a current upstream Celeritas build, full Stonecutter/Gradle build, Forge/Fabric/NeoForge client launch, actual Mixin application, rendering tests, or the full pack. Official upstream retrieval returned HTTP 403 in the build environment. Only source is distributed.

The additional [wheel regression](WHEELS.md) checks native routing, a simulated direct-binding fallback and backend-state classification. It compiled WheelStatus against real historical renderer and Flywheel JARs. The NeoForge tick listener still needs the actual client build. The [pack replay](PACKS.md) compares normalized records, not downloaded addon bytes.

The [three renderer adapter regressions](ADAPTERS.md) additionally verify the exact installed mod archives and historical Celeritas anchors, not NeoForge injection or live visual behavior.

The [EMF and FPS cap fixture tests](ENTITY-FPS.md) verify actual stock JARs and the historical renderer's API, including an intentionally altered vertex layout and untouched original FPS limiter code.

The [ETF 0.5 regression](ETF.md) also exercises the live-route adapter classes with isolated Java collaborators. Those results are not an in-game ETF, Mixin, or shader test.

## 0.6 additional verification

See [integration boundaries](INTEGRATIONS-0.6.md) for exact cases. Both full local NeoForge ZIPs were scanned read-only with no parse errors. Nested Veil, harder Sodium dependencies, unrecognized ranges and missing dependency folders remain blockers. All 14 normalized public inventories replay and the four indexed Skyward checksums match. Six real local JARs matched ATM10 inventory fingerprints.

The entrypoints and Guard compile on all six nodes with loader doubles at the corresponding 8/17/21 bytecode levels. The CWB API, Seamless, Bits, ETF 7.2.8, Polytone and Supplementaries tests compile selected Java against genuine addon classes and historical renderer APIs with missing Minecraft and annotation types supplied locally. Runtime endpoints for windows, mod config, Minecraft, Polytone and fluids use doubles. The actual Bits hand-pass holder, historical light data and settings event bus are exercised. The world suite covers 9 fluid pair comparisons, 12 AO selections, 3,072 vertex lights including non-Lumisene controls, and the Polytone worker-local view and null fallback. Both world routes refuse missing live-local metadata. No graphics context was created.

Fabric EMF and CWB were checked through published hashes, generated metadata and mapped doubles only. FastChunkGen is a synthetic contract, not a tested released input. The legacy probe used compiled synthetic subscriber classes. Current clients and real pack startup remain unverified.

## Reproduce

```sh
python3 -m unittest discover -s tests -v
python3 tests/regression.py /path/to/private-fixtures
```

The second command needs Java 21+ (including the compiler and javap modules), and all six inputs below. Names are descriptive; SHA-256 selects the exact version. These files are **not** redistributed. Regression mode writes only to temporary directories. It does not build, install or approve old renderer packages.

| Input | SHA-256 |
|---|---|
| Celeritas Forge MC20.1 2.5.0-dev, older | `c6c6c1dd9e3c388a613f207505e0bccc483bac74fd76eca0420621f1a8664651` |
| Celeritas Forge MC20.1 2.5.0-dev, newer | `17b94c2001f16cac149c496f41c9033f78acfe6f1a9a61ebbc44495fa7bcb75e` |
| Collections of Optimizations 6.0.14-all | `a34127411399f106a541b3df76789fc29e4283f16c6b09aef32ae4f799289e24` |
| Cable Facades 2.1.3, Forge 1.20.1 | `2656981a52e8f6cb9df961b17d8b4c14491548e7a2d278b782836cf3b5b31a1b` |
| Sodium Shadowy Path Blocks 4.1.0, NeoForge 1.21.1 | `97e208085bce5c42bf3e05f59b72c667cf644ccb97c22ebb5dbd05976c6e377a` |
| Veil Sodium Fix 1.0.4, NeoForge 1.21.1 | `8913e5da8f247fc174f2e63dffec874b33e7314146ed30d69b850bde68403c75` |

### Extended runs

In the commands below `core` includes the historical reference files above and `mextras.jar` (MixinExtras 0.5.5). The private `new` and `prior` directories hold the selected stock changes between the two client snapshots; `addons` holds the matching wheel and renderer fixtures from the earlier passes. The integration scripts require exact hashes, platform-specific file names and isolated test data. No private fixture files are shipped. Public inventory URLs and replay names are in [the index](pack-snapshots.json).

```sh
python3 tests/pack_replay.py /path/to/saved-indices
python3 tests/wheel_regression.py "$core" "$addons"
python3 tests/renderhook_regression.py "$addons" "$core"
python3 tests/entity_fps_regression.py "$new" "$addons" "$core"
python3 tests/etf_regression.py "$new" "$core" "$core/mextras.jar"
python3 tests/integration_settings.py "$core/celeritas-forge-mc20.1-2.5.0-dev (1).jar" "$new"/cwb-*.jar
python3 tests/pack_extensions.py "$new" "$prior" "$core" "$addons"
python3 tests/fabric_contract.py "$new" "$core"
python3 tests/instance_regression.py /path/to/previous.zip /path/to/recent.zip
python3 tests/world_regression.py "$new" "$core"
python3 tests/pack_blockers.py "$new" "$prior" "$addons"
```

## Before marking a loader or addon supported

1. On a network-enabled development machine with JDK 25, run `python3 bridge.py latest`. Check the commit against the official source, run the package build and retain its report. If the gate fails, inspect the actual difference instead of relaxing the rule.
2. For each of the six nodes, start a clean disposable client with the freshly built renderer only. Record title screen, client log and in-world result. Repeat with the generated guard. Ensure no duplicate renderer provider or client code on a dedicated server.
3. Add one adapter at a time with the matching staged addon, then test combinations. Check the log for mixin injection errors, missing methods, option registration errors and missing classes. Treat an injection warning or a silently lost option as a failure. Verify the reported Celeritas class witnesses against this build.
4. CoO: change Fast Biome Blend, save, restart and verify persistence; render animated sprites, emissive quads, entity meshes and Copycats' multistate colors. Compare the addon config and effective fit checks. Inspect renderer reload, changing dimensions, and both shader states.
5. Cable Facades: place multiple facades across a chunk boundary, rebuild chunks, revisit after reloading, and compare opaque/transparent faces and tinting.
6. SSPB: verify the options display and persist after restart; confirm no companion renderer lighting mixin is registered. Do not expect the settings UI to restore the disabled renderer feature.
7. Veil Sodium Fix: confirm the report records exactly two obsolete anchors and the fix-only JAR is absent. Do not include Veil 4.5.2 in this Celeritas profile. Test an unknown addon, genuine Sodium, a stale renderer, and a repacked addon as negative controls.
8. Restore the original profile without touching its world or addon files. Do not distribute local derivative JARs.
