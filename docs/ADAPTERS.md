# Additional renderer adapters: NeoForge 1.21.1

These opt-in adapters are independent of the Flywheel handoff. They match exact stock JARs and **only** replace hooks tied to a verified renderer target. No fake Sodium or Embeddium provider, no general mixin cancellation, no remote install or distribution.

| Input | Scope of the Celeritas adapter |
|---|---|
| [Create: Copycats+ 3.0.11](https://modrinth.com/mod/copycats/version/3.0.11%2Bmc.1.21.1-neoforge) | Preserves faces that the copycat model must cull itself. Wraps the real color-provider call to set the multistate sprite's property just for that call, restoring the prior thread-local value even if the renderer throws. Both old renderer mixins are superseded; all other Copycats mixins remain. |
| [MoreCulling 1.0.11](https://modrinth.com/mod/moreculling) | Reapplies the stock world-face culling rule only when enabled and the block opts in. Uses the existing worker-local mutable position without another allocation. Uses Celeritas's leaf-quality result. The old Sodium world-face mixin is replaced; the Sodium-specific item mixin and options screen aren't ported. Ordinary MoreCulling features and configs remain intact. |
| [Fancy World Animations 1.3.10](https://github.com/maDU59/FancyWorldAnimations) | Calls its existing invisible-model logic only for an active block animation. Existing Celeritas batching/rendering still runs. The reused context is restored in a finally block. Unrelated vanilla and Iris shadow mixins stay in place; the shadow signature is checked. |

Copycats face ownership comes before MoreCulling's generic rule. The renderer hooks require one precise target and do not reduce required mixin counts. Compile-only MixinExtras APIs do not bundle another service ([NeoForge is already supplied with MixinExtras](https://github.com/LlamaLad7/MixinExtras)). The published source contains no third-party JARs.

## Inputs and build

Pinned local bytes (SHA-256):

- `copycats-3.0.11+mc.1.21.1-neoforge.jar`: `eab9c71e0cc133c38f1063fc9c892599207240a1f0559ce1e3ecddc4ad7aa759`
- `moreculling-neoforge-1.21.1-1.0.11.jar`: `fbde3e7f2d0489c465c6b9f1642e53b9ef9b07126b505ab0193fa8679f0466e1`
- `fwa+1.21.1-neoforge-1.3.10.jar`: `4a61037c9acdbce7106c7f42c76ff15764bdc782a8b5db11d8995308dd8ea09f`

A `bridge.py audit` report recognizes only these specific NeoForge artifacts. To build, pass any subset of the stock JARs to the build step for 1.21.1-neoforge. Before opening the profile, also provide the other dependencies these mods normally need (e.g. Create and Cloth Config). Do not keep both original and staged versions. Wheel staging can be opted into with the separate `--wheel-mods` flag; it is not required for these adapters.

The [official repository](https://git.taumc.org/embeddedt/celeritas) showed HEAD `5925263e72109663e344bcd1b03565bb86b2a548` during review. Direct official Git access returned HTTP 403. The older reviewed pin remains in the fail-closed build gate. **The live build will refuse to use an old checkout while HEAD differs.** To enable a current production build, review the new official source/target bindings, update the production pin, then run the tests and a clean NeoForge test instance. Don't just edit the SHA to make the check pass.

## Verification and limitations

```sh
python3 -m unittest discover -s tests -v
python3 tests/renderhook_regression.py /path/to/private-stock-jars /path/to/historical-renderers
```

The regression uses the exact real addon JARs above and the newer historical Forge 1.20.1 Celeritas ABI archive in [TESTS.md](TESTS.md). It validates exact anchors and signatures, rejects a missing anchor and repacked inputs, proves every unrelated entry byte-identical, and checks co-generation with the wheel profile. It does not run NeoForge Mixin, compile the complete client or prove compatibility with the current renderer. Use the packaged [recorded output](TEST-OUTPUT.txt) to distinguish tested and untested behavior.

Before adopting this in a real pack:

1. Verify the exact five bridge injectors applied and that the old intended stock targets are absent from the staged configs. Verify no duplicate providers.
2. Check Copycats with two differently tinted materials, connected partial faces, reload and chunk borders. Repeat with MoreCulling off, then on; regular opaque faces must still use MoreCulling's own predicate.
3. Exercise MoreCulling's opt-out, leaves with distinct renderer quality settings, and distant leaves versus near faces. Check memory allocation and chunk rebuild throughput before making speed claims.
4. Exercise FWA chest, bell and ordinary block visibility during and after animations; test chunk rebuilds and resource/shader reload. Inspect the retained shadow hook in an actual shader pack, including the no-shader path.
5. Check normal SSPB settings if present. **Do not enable its old lighting mixin.**

The three adapters above are not applied to Fabric or legacy Forge. See [0.6](INTEGRATIONS-0.6.md) for the separate Fabric candidates and legacy probe. Cable Facades 2.1.4 NeoForge, Sodium Extra, and Reese's settings need matching platform ABI review; no adaptation of unrelated game or renderer mods is implied.
