# Flywheel and Colorwheel: native shader handoff

**Keep Flywheel. Avoid two shader implementations.** [Celeritas PR 49](https://git.taumc.org/embeddedt/celeritas/pulls/49) integrated a Colorwheel-derived Flywheel backend for shaders. Upstream specifies Flywheel 1.0.6 or newer and explains why its renderer internals differ from stock Iris. That is not the same as implementing standalone Colorwheel's mod ID, all its APIs, Patcher, shader patches, or every new standalone feature.

## What this preview accepts

The opt-in build profile is **only Minecraft 1.21.1 NeoForge**, with exact original bytes. Other nodes have read-only inventory and preflight. The version number alone never authorizes a change.

| Local input | SHA-256 | Handling |
|---|---|---|
| [Create 6.0.10](https://modrinth.com/mod/create/version/UjX6dr61) | `ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a` | Includes the Flywheel below as a declared JarJar dependency. |
| Flywheel 1.0.6 | `31dda15c205eb596d3b3449ef03f6af7363a6cd35b3da4bfe916b304f9e5337e` | Identical nested copies in Create and Mechanicals resolve to one version. Standalone only without any nested host. |
| Mechanicals 1.1.6 | `0ce9bb97a68a2fc7340695eacd5b9898f2dc481dc6384df62bfb10c92c9de549` | Same nested 1.0.6 as Create and same [1.0.6,2.0) range. |
| Vanillin 1.1.4-49 | `1ea25a39b1a25f66a88b73789811371b216aa5668117b62811969db9f4cb53df` | Declares 1.0.7-49 or newer. Binds existing animation callbacks to verified SpriteUtil. |
| Flywheel 1.0.7-49 | `05d170be7d3b46b5bcfe2672e9530ac50ac2dedb44999065bde3c4999079dba3` | Only as the exact nested Vanillin candidate. |
| [Colorwheel 1.3.3](https://modrinth.com/mod/colorwheel/version/jDPIQMH7) | `41674df89ec29fed6ec5518a8a9029c88a2ecd6cfbd82193772146dd7cd6259a` | Optional stock input. Never copied alongside the verified native backend. |

[Colorwheel's official project](https://modrinth.com/mod/colorwheel) lists 1.20.1 and 1.21.1, not 1.16.5 or 1.18.2. Separate 1.20.1 Forge [releases exist](https://www.curseforge.com/minecraft/mc-mods/colorwheel/files/7397568); that doesn't make any standalone build safe to stack onto Celeritas. For **1.20.1 Forge**, upstream notes older Create bundles can contain Flywheel 1.0.2. A compatible same-loader 1.0.6+ provider and actual loader selection must be verified independently. This preview refuses ambiguous duplicate providers rather than guessing the winner. **1.16.5/1.18.2 Forge** Flywheel 0.x requires its own legacy rendering work; never transplant the 1.x JAR.

### Several hosts, one reviewed version

The resolution model accepts these exact host bytes, nested Maven coordinates, paths and ranges only. With Vanillin, 1.0.7-49 is the only one of the two offered versions satisfying all constraints; without it Create and Mechanicals supply identical 1.0.6. Each container is preserved. Duplicate host copies, mixed standalone/nested providers, altered releases and unknown ranges are refused. Actual loader resolution is still an in-game acceptance step. The native-remapper path leaves Create and Mechanicals unchanged. Vanillin changes only its animation provider gate and two SpriteUtil links. A simulated direct-binding fallback checks every affected nested payload independently.

For Bits 'n' Tracks, production requires Create and all three other non-platform dependencies in the inspected folder. **Sable 2.0.6 bundles a conflicting Veil.** Omitting Sable from the inspection is not a valid workaround. See [integration notes](INTEGRATIONS-0.6.md).

## Why not just load both?

The stock 1.3.3 NeoForge binary requires Iris 1.8.0+, optionally binds Flywheel [1.0.0,2.0.0), and declares Iris Flywheel Compat incompatible. Its common and NeoForge mixin configs hook Iris rendering and shader compilation, Flywheel storage/mesh generation, Create and Ponder. The newer archived Celeritas reference instead has its own integrated indirect and instanced paths, a Flywheel minimum of 1.0.6, and a Colorwheel version constraint of `(,0)`. An Iris identity alone is not enough. Do not delete a declared conflict or impersonate Colorwheel to bypass a dependent mod.

## Run

1. Use Python 3.11+ and a copy of your intended client mods folder. Keep your real instance unchanged. Remove competing renderers from the copy only: stock Sodium, Embeddium, Rubidium, Iris, Oculus and any old bridge. Do not include Colorwheel Patcher, Iris Flywheel Compat or addons requiring standalone Colorwheel. The exact standalone Colorwheel above may stay in the input so its exclusion appears in the report. Never edit the original JARs.
2. Run the two read-only checks below. Only enabled top-level JARs and declared nested libraries are inspected, not disabled files, arbitrary subfolders, post-launch transforms or user-installed shader packs. Dependency or class links can be dormant. A missing static reference cannot prove absence of reflection. Unreviewed provider, loader or consumer conflicts stop the wheel build. Metadata inspection is not a general dependency solver.

```sh
python3 bridge.py inventory 1.21.1-neoforge /copy/mods
python3 bridge.py wheels 1.21.1-neoforge /copy/mods
```

3. A local Celeritas 2.6 reference can be probed with `wheels ... --renderer /path/to/local.jar`. It is not certified. Production always checks the official source commit and builds Celeritas afresh. With a JDK 25 toolchain, Git, network access and a new output directory:

```sh
python3 bridge.py build 1.21.1-neoforge --wheel-mods /copy/mods --out ../wheel-test
```

4. Only the reviewed provider, companion and renderer are staged, plus any explicitly selected addon profiles. To opt into SSPB settings for that same build, pass its stock JAR as a positional argument before the flags. Supply other required dependencies separately in the disposable test profile; don't copy all original JARs back. Check `report.json` for selected mode, original/output hashes, and external action. Do not distribute derivatives. Restore by discarding the test profile.
5. Verify the title screen, load a disposable world and compare Create shafts, belts, bearings, trains and Ponder with shaders off, then turn on a supported shader pack. Reload the shader, cross a chunk boundary and change dimensions. Watch faces, duplicate geometry, moving shadows and transparent surfaces. Inspect logs for failed injections, shader compilation and late backend fallback, not just a successful launch.

## Runtime signal

With this profile the client samples every 100 in-world client ticks (using the [NeoForge client event](https://raw.githubusercontent.com/neoforged/NeoForge/1.21.1/src/main/java/net/neoforged/neoforge/client/event/ClientTickEvent.java)) and logs only state changes. It checks the actual current Flywheel backend object against the two renderer-owned instances. It does not set a backend or modify graphics settings.

- `[Celeritas Bridge] Flywheel: native-indirect` or `native-instancing`: a native backend is selected while shaders are enabled. This is not proof every draw is accelerated or visually correct.
- `shaders-off`: ordinary Flywheel operation; no shader-backend claim.
- `flywheel-not-detected`, `flywheel-off` or `shaders-on-no-native-backend`: do not claim shader acceleration. Check mod resolution, shader support, hardware limits and log errors. No invasive override is attempted.

## Integration checks

- Require a registered, gated native mixin config and verify five target owners, four shader assets, an actual Iris initialization call, the selected backend classes and linkage to Flywheel. Refuse drift. The historical class layout is a hypothesis for the current NeoForge build until it passes these checks.
- Flywheel's old Embeddium event bus moved to Celeritas's API namespace. Check the erased lambda, event bus field, listener, section builder and block-entity filter. If a recognized native legacy remapper is present, use it and copy the original byte-for-byte. Its presence does not prove that it installed successfully at runtime.
- Only if that remapper is absent, the old API is absent and the verified new contract matches, bind six constant-pool strings in the one pinned Flywheel integration class. Keep method bytecode, loader metadata and unrelated entries unchanged. Recheck the nested archive and outer Create wrapper. Unknown remapper shapes fail closed.
- The generated client metadata requires the selected Flywheel and, if applicable, Create versions. It rejects competing Colorwheel/Patcher/Iris Flywheel Compat IDs. The guard locks key Flywheel and Celeritas class hashes. Other bridge profiles do not compile or load the wheel listener.

## Verification

```sh
python3 tests/wheel_regression.py /path/to/archived-renderers /path/to/stock-inputs
```

Requires the Create and Colorwheel originals above and both archived binaries from [TESTS.md](TESTS.md). The test reads Flywheel out of the actual Create JAR. It checks the older negative control, the newer native routing control, a simulated absence of the remapper, a re-pack and conflicting mods. The diagnostic class compiles against real Flywheel and archived Celeritas APIs, and six status branches are exercised without initializing a GPU. **Neither historical Forge 1.20.1 binary is usable as NeoForge 1.21.1.** The production build rejects both. No live shader/client, full Gradle build, or NeoForge listener execution was verified here.
