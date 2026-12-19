from pathlib import Path
from tempfile import TemporaryDirectory
import json
import tomllib
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import warnings
from celeritasbridge.classfile import ClassFile, Refused, calls
from celeritasbridge.jars import Jar, TARGETS, UPSTREAM
from celeritasbridge.audit import audit
from celeritasbridge.profiles import PROFILES
from celeritasbridge.staging import build, check_head, generated_resources


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def archive(self, items):
        file = self.root / "sample.jar"
        with ZipFile(file, "w") as z:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                for name, data in items:
                    z.writestr(name, data)
        return file

    def test_targets(self):
        self.assertEqual(set(TARGETS), {"1.16.5-forge", "1.18.2-forge", "1.20.1-forge",
            "1.20.1-fabric", "1.21.1-neoforge", "1.21.1-fabric"})
        self.assertEqual(len({p.sha for p in PROFILES}), len(PROFILES))
        self.assertTrue(all(p.target in TARGETS and len(p.sha) in (64,128) for p in PROFILES))

    def test_duplicate_entry(self):
        with self.assertRaises(Refused):
            Jar(self.archive([("a",b"a"),("a",b"b")]))

    def test_traversal(self):
        for name in ("../a", "/etc/name", "a/../b", "a\\b", "C:/a"):
            with self.subTest(name=name), self.assertRaises(Refused):
                Jar(self.archive([(name, b"a")]))

    def test_signature_refusal(self):
        for name in ("META-INF/ORIGINAL.SF", "META-INF/TEST.RSA", "META-INF/SIG-FOO"):
            arc = Jar(self.archive([(name, b"signed"), ("x",b"x")]))
            with self.assertRaises(Refused):
                arc.derive(self.root / "bad.jar", {"x":b"y"})

    def test_original_never_overwritten(self):
        source = self.archive([("x", b"x")])
        jar = Jar(source)
        before = source.read_bytes()
        with self.assertRaises(Refused):
            jar.derive(source, {"x":b"y"})
        self.assertEqual(before, source.read_bytes())

    def test_truncated_class_and_instruction(self):
        with self.assertRaises(Refused): ClassFile(b"\xca\xfe\xba\xbe")
        with self.assertRaises(Refused): list(calls(b"\x11\x00"))

    def test_instruction_lookalike_does_not_count(self):
        self.assertEqual(list(calls(bytes([17, 185, 0, 177]))), [])
        self.assertEqual(list(calls(bytes([185, 0, 2, 1, 0, 177]))), [(185, 2)])

    @patch("celeritasbridge.staging.command")
    def test_latest(self, cmd):
        cmd.return_value = UPSTREAM["reviewed"] + "\trefs/heads/stonecutter"
        self.assertEqual(check_head(), UPSTREAM["reviewed"])
        self.assertIn("https://git.taumc.org/embeddedt/celeritas.git",cmd.call_args.args[0])

    @patch("celeritasbridge.staging.command", return_value="f"*40 + "\trefs/heads/stonecutter")
    def test_newer_fails_closed(self, _):
        with self.assertRaisesRegex(Refused, "New upstream"): check_head()

    @patch("celeritasbridge.staging.command", side_effect=OSError("offline"))
    def test_offline_no_fallback(self, _):
        with self.assertRaises(OSError): check_head()

    @patch("celeritasbridge.staging.command")
    def test_no_unknown_addon_or_output(self, cmd):
        addon = self.archive([("fabric.mod.json", json.dumps({"id":"demo","version":"1.0","name":"Demo",
            "depends":{"sodium":"*"}}))])
        out = self.root / "staged"
        with self.assertRaises(Refused):
            build("1.21.1-fabric", [addon], out)
        self.assertFalse(out.exists())
        cmd.assert_not_called()
        report, refused = audit("1.21.1-fabric", [addon])
        self.assertTrue(refused)
        self.assertEqual(report["addons"][0]["dependencies"][0]["kind"],"depends")

    @patch("celeritasbridge.staging.command")
    def test_existing_output_or_live_mods(self, cmd):
        for out in [self.root, self.root / "mods"]:
            with self.assertRaises(Refused): build("1.20.1-forge", [], out)
        cmd.assert_not_called()

    def test_only_the_two_reviewed_fix_anchors_are_omissions(self):
        self.assertEqual([p.key for p in PROFILES if p.action == "omit-fix"], ["veil-fix"])

    def test_generate_six_templates_no_provides(self):
        # A deliberately synthetic *resource-only* witness, not a mod or loader test.
        class Resource:
            data = b"resource-format fixture"
            sha = "0"*64
            def getclass(self, _): return self
        for target in TARGETS:
            root = self.root / target
            generated_resources(root, target, "2.6.0-dev", Resource(), [])
            mc, loader = target.split("-")
            if loader == "fabric":
                obj = json.loads((root/"fabric.mod.json").read_text())
                self.assertNotIn("provides",obj)
                self.assertEqual(obj["id"],"celeritasbridge")
                self.assertEqual(obj["name"],"Celeritas Bridge")
                self.assertEqual(obj["entrypoints"]["client"], ["dev.glitchslayed.celeritasbridge.FabricClient"])
                self.assertEqual(obj["depends"]["minecraft"],mc)
            else:
                file = "neoforge.mods.toml" if loader == "neoforge" else "mods.toml"
                obj = tomllib.loads((root/"META-INF"/file).read_text())
                self.assertEqual([m["modId"] for m in obj["mods"]], ["celeritasbridge"])
                self.assertEqual(obj["mods"][0]["displayName"], "Celeritas Bridge")
                deps = obj["dependencies"]["celeritasbridge"]
                self.assertEqual(next(d for d in deps if d["modId"]=="minecraft")["versionRange"], f"[{mc}]")
            self.assertTrue((root/"celeritasbridge.lock").is_file())
            self.assertFalse((root/"celeritasbridge.sspb.mixins.json").exists())

    def test_sspb_settings_only_no_renderer_mixins(self):
        class Resource:
            data = b"resource-format fixture"
            sha = "0"*64
            def getclass(self, _): return self
        profile = next(p for p in PROFILES if p.key == "sspb")
        root = self.root / "settings"
        generated_resources(root, profile.target, "2.6.0-dev", Resource(), [(profile, Resource())])
        self.assertEqual((root/"celeritasbridge.sspb.options").read_bytes(), b"settings-only\n")
        self.assertFalse((root/"celeritasbridge.sspb.mixins.json").exists())
        meta = tomllib.loads((root/"META-INF/neoforge.mods.toml").read_text())
        self.assertNotIn("mixins", meta)
        self.assertTrue(any(x["modId"] == "sspb" for x in meta["dependencies"]["celeritasbridge"]))
        self.assertNotIn("SmoothLightPipeline", (root/"celeritasbridge.lock").read_text())
        adapter = Path(__file__).resolve().parents[1] / "adapters/sspb"
        self.assertEqual([f.name for f in adapter.rglob("*.java")], ["ShadowOptions.java"])
