#!/usr/bin/env python3
"""Optional replay on two exact NeoForge 1.21.1 local instance snapshots, in chronological order.
Print only aggregate pack counts. No extraction or modification of the supplied ZIPs.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge.packscan import scan_archive,brief
from celeritasbridge.classfile import require
from celeritasbridge.wheels import TARGET


def verify(previous,recent):
    for source,expect in ((previous,(237,399,13)),(recent,(238,419,14))):
        report=brief(scan_archive(TARGET,source))
        shape=(report["top_level"],report["scanned"],len(report["exact_candidates"]))
        require(not report["errors"] and shape==expect,"Changed instance snapshot")
        require(len(report["nested_foreign_metadata"])==2,"Wrong foreign helper count")
        require(any(e["ids"]==[["bits_n_tracks"],["sable"],["veil"]] and
                    e["links"]==["requires","bundles"] and set(e["blocked_renderer_ids"])=={"embeddium","celeritas"}
                    for e in report["conflict_paths"]),"Nested Sable/Veil blocker not found")
        print("Instance: %d direct, %d including nested, %d exact profile candidates; Sable/Veil edge confirmed"%shape)


if __name__=="__main__":verify(*map(Path,sys.argv[1:]))
