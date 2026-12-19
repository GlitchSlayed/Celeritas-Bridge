# Entity models and exact FPS cap: 1.21.1 NeoForge

For the separate experimental Fabric EMF 3.3.16 routes on 1.20.1 and 1.21.1, see [0.6](INTEGRATIONS-0.6.md). There is no Fabric FPS cap port here.

Both NeoForge adapters are optional. They match stock inputs byte-for-byte and inherit the existing Celeritas source gate. No extra visual features are force-enabled. The source ZIP contains no redistributed mod JARs.

| Exact stock input | SHA-256 | Adapter |
|---|---|---|
| [Entity Model Features](https://modrinth.com/mod/entity-model-features) 3.3.16 NeoForge | `6659abb43eb0ffd48c94768844330aa64e0e5794f8d4253db62a9f9bede08156` | Switches two reflective constants from Sodium's writer and entity format to Celeritas's writer and ModelVertex. Keeps EMF's activation, validation and error fallback. |
| [Sodium FPS Cap Fix](https://modrinth.com/mod/sodiumfpscapfix/version/Gz3mWBeW) 1.0.37 NeoForge | `da6f32a65fde3eaa0772c8e7df2daa938efcec9d46908fbaf4ccd154731de500` | Connects the existing Celeritas Max Framerate row to a numeric editor backed by the stock parser, range, persistence and limiter; no competing limiter or forged Sodium ID. |

EMF requires its normal [Entity Texture Features](https://modrinth.com/mod/entitytexturefeatures) dependency. The optional fast vertex writer uses a fixed **36-byte** base entity format. The preflight checks the stride plus the position, color, UV, overlay, light and normal layout, the format source, and the actual writer signatures. The additional EMF mixin keeps the stock vertex fallback while a shaderpack is active. It never substitutes a shorter stride into a shader-specific extended format.

FPS Cap Fix stays within its actual **10–1,000,000 FPS** saved range. Its internal 1,000,001 limiter cutoff is not a selectable cap. The row stages the change; **Apply** or **Undo** remains part of Celeritas's existing options workflow. The editor is not a new "Unlimited" override. Stock Vanilla options mixins and their launcher checks remain intact.

## Open integrations and readiness

- **ETF 7.2.9** now has its own [0.5 boundary adapter](ETF.md). The legacy Sodium target identified by this originally 0.4 regression was not restored; the adapter follows the actual ModelPart route.
- **Legacy Flywheel** remains a separate project. Enigmatica 6 uses [Flywheel 0.2.5](https://www.curseforge.com/minecraft/mc-mods/flywheel/files/3535459); Enigmatica 8 uses [Flywheel 0.6.8.a](https://www.curseforge.com/minecraft/mc-mods/flywheel/files/4341461). Obtain those originals plus their exact Create builds for API checking and visual tests. The official release listing was reachable, but the exact artifact downloads returned HTTP 403. Do not apply the modern wheel handoff to either.
- **Fabric** EMF/ETF and other versions are not accepted by these profiles. The inventories show the projects in the Fabric optimization packs, not the same binary or loader. The specific Indium 1.20.1 pack artifact could not be fetched either. No ignore lists were added.
- The [official Celeritas source](https://git.taumc.org/embeddedt/celeritas) still showed `5925263e72109663e344bcd1b03565bb86b2a548` when checked. Direct Git returned HTTP 403. The older reviewed pin remains fail-closed. Review and build the actual upstream revision before producing a live JAR.

## Reproduce

```sh
python3 tests/entity_fps_regression.py /path/to/emf-and-etf /path/to/fps-fix-and-historical-celeritas
```

Use the exact EMF and FPS Fix above, ETF 7.2.9 (`d213305d24fe54359a2db913d2abb0fa57c55f5a3a9b25b6173ed3717ac777d6`) and the newer historical renderer from [TESTS.md](TESTS.md). The regression checked derivative archive equality outside expected entries, original JVM instruction bytes for EMF, renderer API presence, layout drift refusal, the FPS option anchor, and the selected companion config. It ran **no** game launch or Java build of the NeoForge client UI.

On a disposable current NeoForge build, test EMF custom entities with its fast writer on/off and with shaders off/on, including reload. Verify no corrupt vertices, missing overlays or stale buffers. For FPS, try 10, 144, 261 and 360; test invalid/empty strings, Cancel, Apply, Undo, world transitions and restart persistence. Measure frame times with vsync and background FPS effects controlled. Don't infer speed or power savings from the source review.
