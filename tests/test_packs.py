"""Offline inventory and refusal tests, without loading any Java classes."""
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from celeritasbridge.classfile import Refused
from celeritasbridge.jars import ROOT,TARGETS
from celeritasbridge.packscan import inventory,scan_folder
from celeritasbridge.staging import build
from celeritasbridge.wheels import preflight,TARGET


def content(entries):
    stream=BytesIO()
    with ZipFile(stream,"w") as archive:
        for name,data in entries.items(): archive.writestr(name,data)
    return stream.getvalue()


class PackTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)

    def write(self,name,data):
        path=self.base/name
        path.write_bytes(data if isinstance(data,bytes) else data.encode())
        return path

    def test_snapshot_coverage(self):
        rows=json.loads((ROOT/"docs/pack-snapshots.json").read_text())
        self.assertEqual(set(TARGETS),{row["target"] for row in rows})
        self.assertEqual(sum(r["records"] for r in rows[:7]),1699)
        self.assertEqual(sum(r["records"] for r in rows),2945)
        self.assertEqual(sum("sha512" in x for row in rows for x in row["leads"]),45)
        for row in rows:
            self.assertEqual(len(row["leads"])+row["unmapped"],row["records"])
            self.assertRegex(row["normalized_sha256"],"^[0-9a-f]{64}$")

    def test_dotted_single_jar_audit(self):
        from celeritasbridge.audit import report
        meta='[[mods]]\nmodId="test"\nversion="1"\n[[dependencies.test.1]]\nmodId="sodium"\ntype="required"\nside="SERVER"\n'
        data=report(self.write("test.jar",content({"META-INF/neoforge.mods.toml":meta})),TARGET)
        self.assertEqual(data["dependencies"][0]["owner"],"test.1")
        self.assertFalse(any("Hard Sodium" in line for line in data["notes"]))
        self.assertEqual((data["renderer_owners"],data["referring_classes"]),({},[]))

    def test_index_drift_does_not_bless_changes(self):
        from celeritasbridge.survey import drift
        sample=self.write("new.toml",'[[files]]\nfile="mods/iris.pw.toml"\nhash="'+"a"*64+'"\n')
        result=drift("additive1.20.1.toml",sample)
        self.assertTrue(result["review_required"] and result["normalized_changed"] and result["raw_index_changed"])
        self.assertTrue(any(x["project"]=="iris" and x["after"] for x in result["changed_leads"]))
        with self.assertRaises(Refused):drift("atm10.json",sample)
        with self.assertRaises(Refused):drift("../unknown",sample)

    def test_crash_assistant(self):
        f="neoforge-21.1.268 (modloader)"
        jar="copycats-3.0.11.jar"
        pack={f:{"jarName":f,"modId":"neoforge","version":"neoforge-21.1.268"},
              jar:{"jarName":jar,"modId":"copycats","version":"3.0.11","modrinthHash":"a"*40},
              "paint.zip (resourcepack)":{"jarName":"paint.zip (resourcepack)"}}
        path=self.write("atm.json",json.dumps(pack))
        row=inventory(TARGET,path)
        self.assertEqual(row["records"],1)
        self.assertEqual(row["leads"][0]["sha1"],"a"*40)
        with self.assertRaises(Refused):inventory("1.20.1-forge",path)
        pack[jar]["modrinthHash"]="g"*40
        with self.assertRaises(Refused):inventory(TARGET,self.write("drift.json",json.dumps(pack)))
        with self.assertRaises(Refused):inventory(TARGET,self.write("dup.json",'{"a":1,"a":2}'))

    def test_survey(self):
        from celeritasbridge.survey import survey
        report=survey()
        self.assertEqual(len(report["by_target"]),6)
        self.assertEqual((report["editions"],report["records"],report["leads"]),(14,2945,139))
        for target,node in report["by_target"].items():
            self.assertTrue(node["priorities"],target)
            self.assertTrue(all(x["edition_count"]<=node["editions"] for x in node["priorities"]))

    def test_instance_zip_nested_conflict(self):
        from celeritasbridge.packscan import scan_archive,brief
        meta="META-INF/neoforge.mods.toml"
        inner=content({meta:'[[mods]]\nmodId="veil"\nversion="4.3.2"\n[[dependencies.veil]]\n'
                            'modId="celeritas"\ntype="incompatible"\n'})
        child="META-INF/jarjar/veil.jar"
        host=content({meta:'[[mods]]\nmodId="sable"\nversion="2.0.6"\n',
             "META-INF/jarjar/metadata.json":json.dumps({"jars":[{"path":child}]}),child:inner})
        consumer=content({meta:'[[mods]]\nmodId="bits_n_tracks"\nversion="3.1.0"\n'
                               '[[dependencies.bits_n_tracks]]\nmodId="sable"\ntype="required"\n'})
        pack=content({"mods/host.jar":host,"mods/consumer.jar":consumer,
                      "mods/disabled/old.jar":b"not an installed mod","mods/disabled.jar.disabled":b"bad"})
        report=brief(scan_archive(TARGET,self.write("real.zip",pack)))
        self.assertEqual((report["top_level"],report["scanned"],report["errors"]),(2,3,[]))
        path=next(p for p in report["conflict_paths"] if len(p["links"])==2)
        self.assertEqual(path["ids"],[["bits_n_tracks"],["sable"],["veil"]])
        self.assertEqual(path["links"],["requires","bundles"])
        self.assertEqual(report["ignored_nested_or_backup_jars"],1)

    def test_dotted_toml_key(self):
        from celeritasbridge.packscan import metadata_edges
        q={"dependencies":{"1":{"21-1":{"10":[{"modId":"sodium","type":"required"}]}}}}
        self.assertEqual(next(metadata_edges(q,"neoforge"))["owner"],"1.21-1.10")

    def test_nested_foreign_library_report_not_provider(self):
        child="META-INF/jarjar/lib.jar"
        lib=content({"fabric.mod.json":json.dumps({"id":"flywheel","version":"forged"})})
        host=content({"META-INF/neoforge.mods.toml":'[[mods]]\nmodId="parent"\nversion="0"\n',
                      "META-INF/jarjar/metadata.json":json.dumps({"jars":[{"path":child}]}),child:lib})
        self.write("outer.jar",host)
        report=scan_folder(TARGET,self.base)
        item=report["jars"][1]
        self.assertEqual(item["ids"],{})
        self.assertEqual(item["foreign_metadata"]["fabric"]["ids"],{"flywheel":"forged"})
        gates=preflight(TARGET,self.base)[0]
        self.assertEqual(gates["providers"],[])
        self.assertTrue(any("unknown nested foreign" in r for r in gates["blockers"]))
        self.write("wrong.jar",lib)
        self.assertTrue(scan_folder(TARGET,self.base)["errors"])

    def test_ambiguous_instance(self):
        from celeritasbridge.packscan import scan_archive
        with self.assertRaises(Refused):
            scan_archive(TARGET,self.write("bad.zip",content({"mods/a.jar":b"","a.jar":b""})))
        with self.assertRaises(Refused):
            scan_archive(TARGET,self.write("same.zip",content({"a.jar":b"","A.jar":b""})))

    def test_cf_archive_and_wrong_target(self):
        data={"manifestType":"minecraftModpack","minecraft":{"version":"1.20.1",
              "modLoaders":[{"id":"forge-47.4.28"}]},"files":[{"projectID":908741,"fileID":5681725},
              {"projectID":44,"fileID":55}]}
        path=self.write("pack.zip",content({"manifest.json":json.dumps(data)}))
        record=inventory("1.20.1-forge",path)
        self.assertEqual(record["leads"][0]["project"],"embeddium")
        self.assertEqual(record["unmapped"],1)
        with self.assertRaises(Refused):inventory(TARGET,path)

    def test_mrpack_no_substring_kill_switch(self):
        data={"game":"minecraft","dependencies":{"minecraft":"1.21.1","fabric-loader":"0.16"},
              "files":[{"path":"mods/"+f,"hashes":{"sha1":"1"*40}} for f in
                       ("not-sodium-1.0.jar","sodium-extra-0.6.jar","sodium-0.6.jar")]}
        path=self.write("a.mrpack",content({"modrinth.index.json":json.dumps(data)}))
        rec=inventory("1.21.1-fabric",path)
        self.assertEqual([r["project"] for r in rec["leads"]],["sodium-extra","sodium"])
        self.assertEqual(rec["unmapped"],1)
        self.assertFalse(rec["runtime_verified"])

    def test_packwiz_deterministic(self):
        rows=['[[files]]\nfile="mods/'+s+'.pw.toml"\nhash="'+"1"*64+'"\n' for s in ("iris","sodium")]
        a=inventory(TARGET,self.write("a.toml","".join(rows)))
        b=inventory(TARGET,self.write("b.toml","".join(reversed(rows))))
        self.assertEqual(a["normalized_sha256"],b["normalized_sha256"])
        with self.assertRaises(Refused):inventory(TARGET,self.write("bad.toml","".join(rows*2)))

    def test_markdown_labels(self):
        rec=inventory(TARGET,self.write("modlist.md","* [[Forge] Foo.jar](https://www.curseforge.com/minecraft/mc-mods/foo/files/12)"))
        self.assertEqual(rec["records"],1)
        self.assertFalse(rec["leads"])

    def test_fabric_nested_consumer(self):
        inner=content({"fabric.mod.json":json.dumps({"id":"dependent","version":"1","depends":{"colorwheel":"*"}})})
        self.write("a.jar",content({"fabric.mod.json":json.dumps({"id":"host","version":"1","jars":[{"file":"nested.jar"}]}),
                                  "nested.jar":inner}))
        rec=scan_folder("1.21.1-fabric",self.base)
        self.assertEqual(rec["scanned"],2)
        self.assertEqual(rec["jars"][1]["edges"][0]["id"],"colorwheel")
        self.assertTrue(any("consumer" in m for m in preflight("1.21.1-fabric",self.base)[0]["blockers"]))

    def test_jarjar_aliases_count_once(self):
        path="META-INF/jarjar/flywheel.jar"
        child=content({"META-INF/neoforge.mods.toml":'[[mods]]\nmodId="flywheel"\nversion="0.6.8.a"\n'})
        data=content({"META-INF/neoforge.mods.toml":'[[mods]]\nmodId="create"\nversion="0.5"\n',
             "META-INF/jarjar/metadata.json":json.dumps({"jars":[{"path":path}]*2}),path:child})
        self.write("unrelated-name.jar",data)
        res,candidate=preflight(TARGET,self.base)
        self.assertIsNone(candidate)
        self.assertEqual(len(res["providers"]),1)
        self.assertTrue(any("0.x" in m for m in res["blockers"]))

    def test_broken_or_unsafe_archive(self):
        self.write("bad.jar",b"broken")
        self.write("traversal.jar",content({"META-INF/jarjar/metadata.json":json.dumps({"jars":[{"path":"../x.jar"}]})}))
        self.assertEqual(len(scan_folder(TARGET,self.base)["errors"]),2)

    @patch("celeritasbridge.staging.command")
    def test_wrong_wheels_stop_before_network(self,cmd):
        self.write("unknown.jar",content({"META-INF/neoforge.mods.toml":
                    '[[mods]]\nmodId="colorwheel"\nversion="1.3.3+mc1.21.1"\n'}))
        with self.assertRaises(Refused): build(TARGET,[],self.base/"out",self.base)
        self.assertFalse((self.base/"out").exists())
        cmd.assert_not_called()
