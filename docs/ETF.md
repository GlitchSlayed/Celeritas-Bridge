# Entity Texture Features 7.2.8 and 7.2.9: live ModelPart integration

0.6 adds the earlier NeoForge 7.2.8 binary (SHA-256 `58992c1165c78bc611e1e1d4d2a38e8f54dd628d2c4dcdedbdab98668476568d`). Both versions were separately checked for the same hook and run against the isolated Java collaborators. Select one, never both. The discussion below uses 7.2.9. No Fabric ETF certification is implied.

**Minecraft 1.21.1 NeoForge only.** This opt-in adapter targets the [exact ETF release](https://modrinth.com/mod/entitytexturefeatures/version/ds8cqZB1), from which the stock texture selection, overlay callbacks and provider behavior are retained. It does not install a fake Sodium ID, copy a third-party JAR into distribution, or repurpose a dead renderer entry.

Stock input: `entity_texture_features-7.2.9-1.21-neoforge.jar`. SHA-256: `d213305d24fe54359a2db913d2abb0fa57c55f5a3a9b25b6173ed3717ac777d6`. Its SHA-512 matches the published artifact pin recorded by the originating launcher index.

## Live path and mixin ownership

The archived Celeritas fast-render mixin overrides the lower-level `ModelPart.compile`. It tries the Celeritas vertex writer and uses `EntityRenderer.renderCuboidFast` for simple supported cubes, or the original Minecraft cube compiler when that cannot be used. It does not route whole models through the old Sodium renderer function ETF names. New builds check the corresponding modern Minecraft signatures and refuse to proceed if the writer path is absent or a competing legacy target exists.

The stock, pinned ETF `MixinModelPart` used a HEAD/RETURN pair and a buffer-argument modifier around `ModelPart.render`. The staged copy replaces **just that registration** with a wrap of the same full-model boundary, plus its buffer accessor and two exception guards. All other ETF registrations and payloads retain their original contents. The legacy Sodium hook stays stock and inactive; its native target must be absent. No global mixin rule changes.

- The base pass uses the real Minecraft traversal once. It retains Celeritas's existing choice of accelerated or vanilla vertices. An ended ETF `BufferBuilder` can reacquire its current render layer from the same provider; it is not converted by force to another vertex format.
- The outer render-thread pass delegates emissive and enchanted/glint decisions to ETF's own callbacks. Emissive uses its own layer and packed light. Glint keeps ETF's existing armor-foil provider and original model light. Wrapped nested models and an already-active special pass do not emit another pair of overlays.
- The guard restores the previous model-part depth in a `finally` block. This includes child renders where EMF owns the surrounding depth. Hard failures propagate. If ETF buffer acquisition throws before its normal stack pop, the adapter balances that one scope for both emissive and armor-foil paths. ETF's own later cleanup still handles render callback errors.
- The adapter does not select a shader implementation. It passes ETF's chosen consumers back into the same core render path. EMF's independent shader fallback remains in place. Random texture, shadow, emissive configuration and feature-layer rules outside this ModelPart boundary are not rewritten.

## Try it in an isolated instance

```sh
python3 bridge.py audit 1.21.1-neoforge /path/to/entity_texture_features-7.2.9-1.21-neoforge.jar
python3 bridge.py build 1.21.1-neoforge /path/to/entity_texture_features-7.2.9-1.21-neoforge.jar --out ../etf-test
```

If using the EMF adapter too, pass the exact stock EMF JAR as another positional input before `--out`. Do not install both an original and its staged copy. Other normal dependencies must be supplied separately. There is no pack-wide override.

The [official Celeritas repository](https://git.taumc.org/embeddedt/celeritas) still showed `5925263e72109663e344bcd1b03565bb86b2a548` during this pass; Git retrieval returned HTTP 403. The production build gate does not use the older archived binaries in its place. A source review and an actual build of the new revision are still required.

## Verification

```sh
python3 tests/etf_regression.py /path/to/stock-etf-and-emf /path/to/archived-renderers /path/to/mixinextras-api.jar
```

The fixtures are the ETF JAR above, the exact EMF JAR in [ENTITY-FPS.md](ENTITY-FPS.md), the newer archived Celeritas binary from [TESTS.md](TESTS.md), and MixinExtras 0.5.5 API. Replay verifies the live cuboid and fallback anchors, the exact emissive and armor-foil invocation order, the combined EMF/ETF resource config, and all untouched bytes. Repacked inputs or absent/conflicting hooks are refused. The actual adapter classes compile in the isolated harness against API doubles plus real MixinExtras. Twelve emitted references match the real stock ETF JAR; ten isolated scenarios cover nesting, already-overlay rendering, off-thread/inactive handling, stale buffer reacquisition, and error cleanup. **This does not run Mixin transformation, an actual Minecraft client, or a GPU.**

Before a release: run standalone ETF and ETF+EMF on 1.21.1 NeoForge. Check random texture selection and a known `_e` emissive and enchanted texture. Include a model with nested parts, with and without shaders. Verify a vanilla/non-fused consumer fallback, exactly one overlay of each enabled type per outer model, correct packed light after resource reload, and no state leak into the next entity. Test with both ordinary and explicitly shader-enabled profiles before assuming shader parity.
