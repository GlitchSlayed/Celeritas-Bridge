"""Rank cross-pack leads by edition coverage, with identifiers consistent across providers."""
from collections import defaultdict
import json
from .jars import ROOT,TARGETS
from .legacy import LEGACY,pairs
from .packscan import inventory
from .classfile import require
from .jars import digest

ALIASES = {
  "cubes-without-borders":"cwb","irisshaders":"iris","entitytexturefeatures":"entity-texture-features",
  "entity_texture_features":"entity-texture-features","ferritecore-fabric":"ferritecore",
  "codechicken-lib-1-8":"codechickenlib","sodium-dynamic-lights":"sodiumdynamiclights",
  "sodium-options-api":"sodiumoptionsapi","sodium_shadowy_path_blocks":"sspb",
  "sodium-shadowy-path-blocks":"sspb","sodium_extra":"sodium-extra","entity_model_features":"entity-model-features",
}
# A ranking is intentionally not a patch policy. Distinct packs share many projects.
def survey(target=None):
    records = json.loads((ROOT/"docs/pack-snapshots.json").read_text())
    selected = [target] if target else list(TARGETS)
    result = {}
    for key in selected:
        rows = [x for x in records if x["target"]==key]
        projects=defaultdict(list)
        leads=defaultdict(set)
        for row in rows:
            for lead in row["leads"]:
                name=ALIASES.get(lead["project"],lead["project"])
                projects[name].append({"edition":row["name"]+" "+row["version"],
                                       "input":lead.get("artifact",lead.get("filename",lead["identity"])),
                                       "fingerprint":lead.get("sha512",lead.get("sha1",lead["identity"]))})
                leads[name].add(lead["lead"])
        priorities=[]
        for name,occur in projects.items():
            priorities.append({"project":name,"edition_count":len({x["edition"] for x in occur}),
                               "inspect":sorted(leads[name]),"observed":occur})
        priorities.sort(key=lambda row:(-row["edition_count"],row["project"]))
        result[key]={"editions":len(rows),"records":sum(row["records"] for row in rows),
                     "leads":sum(len(row["leads"]) for row in rows),"priorities":priorities}
        if key in LEGACY:result[key]["legacy_wheels"]=pairs(key)
    return {"mode":"reviewed-snapshots","runtime_verified":False,
            "editions":sum(v["editions"] for v in result.values()),
            "records":sum(v["records"] for v in result.values()),
            "leads":sum(v["leads"] for v in result.values()),
            "by_target":result,
            "scope":"Edition frequency, not popularity or compatibility. Filenames and project IDs never authorize patching. "
                    "Use inventory on installed JARs for actual loader metadata, nested providers and exact profiles."}


def drift(edition, path):
    """Compare saved index identities, without authorizing a new build or downloading anything."""
    catalog=json.loads((ROOT/"docs/pack-snapshots.json").read_text())
    selected=[s for s in catalog if s["local"]==edition]
    require(len(selected)==1, "Select a local label in docs/pack-snapshots.json, e.g. atm10.json")
    saved=selected[0]
    current=inventory(saved["target"],path)
    require(current["format"]==saved["format"],"Expected the same inventory format as "+edition)
    def identities(rows):
        out=defaultdict(set)
        for r in rows["leads"]:
            out[ALIASES.get(r["project"],r["project"])].add(r["identity"])
        return out
    old,new=identities(saved),identities(current)
    changes=[]
    for name in sorted(set(old)|set(new)):
        if old[name]!=new[name]:
            changes.append({"project":name,"before":sorted(old[name]),"after":sorted(new[name])})
    raw_changed=("index_sha256" in saved and digest(path.read_bytes())!=saved["index_sha256"])
    changed=(saved["normalized_sha256"]!=current["normalized_sha256"])
    return {"edition":edition,"target":saved["target"],"records_before":saved["records"],
            "records_after":current["records"],"normalized_changed":changed,
            "raw_index_changed":raw_changed if "index_sha256" in saved else None,"changed_leads":changes,
            "review_required":bool(raw_changed or changed or changes),"runtime_verified":False,
            "scope":"Only recognized lead changes are itemized. A change outside that set still requires review. "
                    "Markdown and Packwiz require the same game and loader as the chosen edition."}
