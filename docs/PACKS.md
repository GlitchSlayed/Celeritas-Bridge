# 14 public pack editions, six supported loader nodes

**2026-12-19 snapshot.** Sampled established kitchen-sink, technical and client optimization packs with publicly inspectable versioned inventories. This is a coverage sample, not a popularity ranking. Counts are per-edition records, not unique mods or in-game runs. Branch URLs can move; [pack-snapshots.json](pack-snapshots.json) locks the normalized selections, release labels, per-file candidates and replay names.

| Target | Official edition | Records | First renderer work |
|---|---|---:|---|
| 1.16.5 Forge | [Enigmatica 6 1.13.0](https://raw.githubusercontent.com/EnigmaticaModpacks/Enigmatica6/master/MODLIST.md) | 359 | Create 0.3.2g and [Flywheel 0.2.5](https://www.curseforge.com/minecraft/mc-mods/flywheel/files/3535459) are legacy. Test moving contraptions and face culling before touching any mixins. |
| 1.18.2 Forge | [Enigmatica 8 2.5.1](https://raw.githubusercontent.com/EnigmaticaModpacks/Enigmatica8/master/MODLIST.md) | 297 | Create 0.5.0.i and [Flywheel 0.6.8.a](https://www.curseforge.com/minecraft/mc-mods/flywheel/files/4341461) still predate the 1.x API. No new workaround veto justified. |
| 1.20.1 Forge | [Monifactory tag 0.14.0](https://raw.githubusercontent.com/Omicron-Industries/Monifactory/0.14.0/manifest.json) | 223 | Forge 47.4.28. [Embeddium 0.3.31](https://www.curseforge.com/minecraft/mc-mods/embeddium/files/5681725) and [Oculus 1.8.0](https://www.curseforge.com/minecraft/mc-mods/oculus/files/6020952) are competing providers. Check other mods' expectations before replacing either. |
| 1.20.1 Fabric | [All of Fabric 7 2.5.3](https://raw.githubusercontent.com/TeamAOF/All-of-Fabric-7/main/MODLIST.md) | 411 | Embeddium 0.3.25 and Iris 1.7.2. Inspect Create Fabric 0.5.1-f's actual nested dependencies; review Copycats tint, face visibility, shader transitions. |
| 1.20.1 Fabric | [Fabulously Optimized 5.4.1](https://raw.githubusercontent.com/Fabulously-Optimized/fabulously-optimized/main/Packwiz/1.20.1/index.toml) | 48 | Sodium 0.5.3, Iris 1.6.10, Indium 1.0.27, Sodium Extra 0.5.1 and Reese's 1.6.5. Verify Fabric Renderer API and connected textures before changing Indium. |
| 1.21.1 Fabric | [Fabulously Optimized 6.5.0](https://raw.githubusercontent.com/Fabulously-Optimized/fabulously-optimized/main/Packwiz/1.21.1/index.toml) | 48 | Sodium 0.6.13, Iris 1.8.8, Sodium Extra 0.6.0 and Reese's 1.8.3. The indexed Reese's filename carries 1.21.4. Do not infer lack of support from that filename. |
| 1.21.1 NeoForge | [Enigmatica 10 1.33.0](https://raw.githubusercontent.com/EnigmaticaModpacks/Enigmatica10/master/MODLIST.md) | 313 | [Create 6.0.10](https://www.curseforge.com/minecraft/mc-mods/create/files/7963363), Embeddium 1.0.15, Iris 1.8.12 and [Cable Facades 2.1.4](https://www.curseforge.com/minecraft/mc-mods/cable-facades/files/8734901). The 1.20.1 Forge 2.1.3 adapter is **not** reusable blindly. |
| 1.16.5 Forge | [Create: Above and Beyond 1.3](https://raw.githubusercontent.com/simibubi/Above-and-Beyond/main/manifest.json) | 136 | Same Create and Flywheel file IDs as Enigmatica 6; one legacy pair to reproduce across both packs. |
| 1.20.1 Forge | [All the Mods 9 main, Forge 47.4.0](https://raw.githubusercontent.com/AllTheMods/ATM-9/main/config/crash_assistant/modlist.json) | 433 | Create 6.0.6, Colorwheel 1.0.0, Embeddium 0.3.31, Oculus 1.8.0; also Sodium Dynamic Lights and Sodium Options API. |
| 1.21.1 NeoForge | [All the Mods 10 main, NeoForge 21.1.268](https://raw.githubusercontent.com/AllTheMods/ATM-10/main/config/crash_assistant/modlist.json) | 494 | Create 6.0.10, Colorwheel 1.3.3 plus Patcher 1.0.5, Copycats+ 3.0.11 and Sodium Extra 0.9.5. Patcher is separate. |
| 1.20.1 Fabric | [Adrenaline 26.6.0+mc1.20.1.fabric](https://raw.githubusercontent.com/skywardmc/adrenaline/dist/versions/fabric/1.20.1/index.toml) | 30 | Indium 1.0.36, Sodium 0.5.13, ImmediatelyFast 1.5.5, ModernFix 5.25.2 and EntityCulling 1.12.3. |
| 1.21.1 Fabric | [Adrenaline 26.5.1+mc1.21.1.fabric](https://raw.githubusercontent.com/skywardmc/adrenaline/dist/versions/fabric/1.21.1/index.toml) | 30 | Better Block Entities 1.3.4, Sodium, EntityCulling and ImmediatelyFast. Check actual Fabric metadata separately. |
| 1.20.1 Fabric | [Additive 26.6.0+mc1.20.1.fabric](https://raw.githubusercontent.com/skywardmc/additive/dist/versions/fabric/1.20.1/index.toml) | 62 | CWB 5.0.0, EMF 3.3.16, ETF 7.2.9, Continuity, Indium, LambDynamicLights and the Sodium settings ecosystem. |
| 1.21.1 Fabric | [Additive 26.6.0+mc1.21.1.fabric](https://raw.githubusercontent.com/skywardmc/additive/dist/versions/fabric/1.21.1/index.toml) | 61 | CWB 5.0.0, EMF 3.3.16, ETF 7.2.9, BBE 1.3.4, Iris 1.8.14-beta.1 and Sodium 0.8.15. |

## Read the coverage by loader

| Target | Editions | Records | Flagged rows |
|---|---:|---:|---:|
| 1.16.5-forge | 2 | 495 | 13 |
| 1.18.2-forge | 1 | 297 | 7 |
| 1.20.1-fabric | 4 | 551 | 41 |
| 1.20.1-forge | 2 | 656 | 20 |
| 1.21.1-fabric | 3 | 139 | 33 |
| 1.21.1-neoforge | 2 | 807 | 25 |
| **Total** | **14** | **2,945** | **139** |

Nine inventories list both a renderer and shader provider. A flagged row is a lead, not a reason to delete or adapt a mod. The sample comprises 1,380 CurseForge-linked file rows, 359 CurseForge project/file pairs, 279 Packwiz mod rows and 927 Crash Assistant JAR entries. The 46 reviewed Packwiz metafiles contributed 45 published SHA-512 values and one SHA-1 value. ATM10 adds 14 SHA-1 values. The four Skyward index bytes were checked against their respective `pack.toml` SHA-256 values. Branch URLs move; the normalized selections here are not a promise about newer releases or user overrides.

## Priority and evidence

1. **NeoForge 1.21.1: wheel and shader consumers.** The [ATM10 inventory](https://raw.githubusercontent.com/AllTheMods/ATM-10/main/config/crash_assistant/modlist.json) matches six actual fixtures by SHA-1: Create, Colorwheel, Copycats+, Iris, ImmediatelyFast and ModernFix. A match identifies a candidate; production edits require a separate stronger hash and ABI checks. The native backend replaces neither Colorwheel Patcher nor every external shader hook. Never stack stock Iris/Sodium on Celeritas. [Companion routes and hard blockers](INTEGRATIONS-0.6.md) explain why we refuse the current Bits/Sable and Veil combination.
2. **Forge 1.20.1: options and lights.** ATM9 names `sodiumdynamiclights-forge-1.0.10-1.20.1.jar` but reports version 1.0.9. Inspect the real binary before targeting either. Sodium Options API reports 1.0.10. Treat the lighting implementation and settings separately. ATM9's Mekalus, Oculus and older Colorwheel also need platform-specific checks. CoO and Cable Facades are pre-existing integrations, not evidence the whole pack supports Celeritas. FastChunkGen is an independent settings lead, not a claimed ATM9 entry.
3. **Fabric 1.20.1 / 1.21.1: preserve UI and world rendering.** Additive pins exact CWB and EMF candidates; adapter tests used mapped doubles only. Verify ETF's model path separately on those Fabric builds. Check Indium/Fabric Renderer API, connected textures, LambDynamicLights, Reese's Sodium Options and Sodium Extra. Do not infer the dependencies of a Fabric release from the NeoForge one. Better Block Entities 1.3.4 is in Adrenaline and Additive 1.21.1. Its NeoForge cousin is a substantial port, not a one-line mod ID fix.
4. **Forge 1.16.5 / 1.18.2: two legacy Flywheel families.** Create: Above and Beyond and Enigmatica 6 both report [Create file 3536025](https://www.curseforge.com/minecraft/mc-mods/create/files/3536025) and Flywheel file 3535459. Enigmatica 8 reports Create 4371807 and Flywheel 4341461. Prioritize client setup, face culling, moving contraptions and the GPU path. A second 1.18.2 lead comes from [All the Mods 7 v1.0.3](https://github.com/AllTheMods/ATM-7/releases/tag/v1.0.3) (Oculus 1.6.4, Oculus Flywheel Compat 0.2.1 and Create 0.5.1.f) and [v1.0.4](https://github.com/AllTheMods/ATM-7/releases/tag/v1.0.4) (Embeddium 0.3.10 and ModernFix 5.14.0). Those are partial release deltas, **not** included as an extra full inventory.

## Reproduce and keep it current

```sh
python3 bridge.py survey
python3 bridge.py survey 1.20.1-forge
python3 bridge.py inventory 1.18.2-forge /path/to/MODLIST.md
python3 bridge.py inventory 1.20.1-forge /path/to/manifest.json
python3 bridge.py inventory 1.20.1-fabric /path/to/index.toml
python3 bridge.py inventory 1.21.1-fabric /path/to/pack.mrpack
python3 bridge.py drift atm10.json /path/to/updated/modlist.json
python3 bridge.py drift additive1.21.1.toml /path/to/updated/index.toml
python3 bridge.py instance 1.21.1-neoforge /path/to/mods.zip
python3 bridge.py instance 1.21.1-neoforge /path/to/copied/mods --full
python3 tests/pack_replay.py /path/to/saved-indices
```

Each snapshot's `source` and `local` fields specify its URL and the local filename for replay. `drift` compares one updated inventory to that fixed baseline; exit 2 signals manual review, including changes outside the known project map. It does not fetch, rewrite the registry, or authorize a new artifact. `instance` accepts direct JARs at archive root or directly under `mods/`, not both. It never extracts JARs to disk. A report with zero parser errors can still list dependencies and conflicts.

The normalized digest is SHA-256 over sorted identities followed by LF: CurseForge slug or project/file, Packwiz path/metafile hash, or Crash Assistant filename, ID, version and optional hash. It is not a raw archive signature or a checksum of every override. Markdown and Packwiz files need the correct loader supplied manually. Unknown project IDs are counted rather than guessed. The Monifactory tag is authoritative; the internal manifest labels itself "development". For Fabulously Optimized see the [5.4.1](https://raw.githubusercontent.com/Fabulously-Optimized/fabulously-optimized/main/Packwiz/1.20.1/pack.toml) and [6.5.0](https://raw.githubusercontent.com/Fabulously-Optimized/fabulously-optimized/main/Packwiz/1.21.1/pack.toml) descriptors. Nested declarations and dormant class references do not prove loader selection, dynamic behavior or visual correctness.
