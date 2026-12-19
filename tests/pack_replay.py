#!/usr/bin/env python3
"""Replay reviewed public mod lists saved locally. Never downloads or executes third-party content."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge.jars import ROOT,digest
from celeritasbridge.classfile import require
from celeritasbridge.packscan import inventory
from celeritasbridge.survey import drift


def main(folder):
    total=0
    for saved in json.loads((ROOT/"docs/pack-snapshots.json").read_text()):
        actual=inventory(saved["target"],folder/saved["local"])
        if "index_sha256" in saved:
            require(digest((folder/saved["local"]).read_bytes())==saved["index_sha256"],
                    "Raw Packwiz index differs from published pack.toml: "+saved["local"])
        require(all(actual[k]==saved[k] for k in ("format","normalized_sha256","records","unmapped")),
                "Index drift: "+saved["name"]+" "+saved["version"])
        require({(x["identity"],x["lead"]) for x in actual["leads"]}==
                {(x["identity"],x["lead"]) for x in saved["leads"]}, "Classification drift")
        print(saved["name"],saved["version"],saved["target"],actual["records"],"records")
        require(not drift(saved["local"],folder/saved["local"])["review_required"],"Spurious drift")
        total+=actual["records"]
    print(total,"pack records; not distinct mods or client tests")


if __name__=="__main__":
    main(Path(sys.argv[1]))
