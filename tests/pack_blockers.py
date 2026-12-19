#!/usr/bin/env python3
"""Pin static blocker evidence. These dependencies are not candidates for auto-removal."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from celeritasbridge.audit import inspect_jar
from celeritasbridge.jars import Jar
from celeritasbridge.classfile import require
from celeritasbridge.packscan import nested
from celeritasbridge.wheels import TARGET

# Folder, filename prefix, hash, external member refs, owners, required Sodium range.
CASES=(
  (0,"neo-voxy-","9a19836df25c2bf10a284bb1a65a8ad67d4823130db7127f00e55caa8c3d18d9",58,22,"[0.8.12,0.9)"),
  (1,"bbe-","24b12daf8cb88b403670976542a029414f68cc4039be0d60f77430c9a8c471d2",70,18,"[0.8.12,)"),
  (2,"reeses-","786acfa0f65c63ad7383c8ee09b652e8a81c6713966d1b544edbd921d9688b1b",130,36,"[0.8.15+mc1.21.1]"),
  (2,"sodium-extra-","87813933edd3779fbce43784e855f464586ae876d3984290a106eb11dbdf41b8",86,27,"[0.8.15+mc1.21.1]"),
  (2,"ImmediatelyFast-","7d7b1d7b9f71d5303e42b2fa45f222a5ab06e0ef5982abb6da5dd9cc449b3702",0,0,None),
  (2,"modernfix-","a2a6c96a5b56a1ab329a6dab1b1ae84eb73942df394201bb53f3904b061d153a",0,0,None),
)

def verify(*folders):
    def one(folder,pattern):
        items=list(folders[folder].glob(pattern+"*.jar"))
        require(len(items)==1,"Expected one "+pattern+" fixture")
        return Jar(items[0])
    for folder,prefix,sha,refs,owners,sodium in CASES:
        jar=one(folder,prefix)
        require(jar.sha==sha,"Wrong fixture: "+prefix)
        row=inspect_jar(jar,TARGET)
        require(row["decision"]=="untouched","Unexpected patch authorization")
        require(row["referenced_renderer_members"]==refs and len(row["renderer_owners"])==owners,
                "Changed reference or owner counts")
        deps=[e["range"] for e in row["dependencies"] if e["id"]=="sodium" and e["kind"]=="required"]
        require(deps==([sodium] if sodium else []),"Unexpected hard dependency")
        require(sum(len(x) for x in row["renderer_owners"].values())==refs,"Unexplained external members")
        print(next(iter(row["ids"])),refs,"renderer members,",owners,"owners; required Sodium:",sodium)
    sable=one(0,"sable-neo")
    require(sable.sha=="9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2","Sable drift")
    paths=[name for name,v in nested(sable,"neoforge") if "veil-" in name and v=="4.3.2"]
    require(len(paths)==1,"Unexpected nested Veil selection")
    child=Jar.from_bytes(paths[0],sable.read(paths[0]))
    for jar,sha in ((child,"774b83887d882dc47cd4d29d140cef0c8677747a6fe7799649f490926a4e0265"),
                    (one(2,"veil-"),"e372d963f6b9162b68a5e4caeabde7e7ffbdf9ddaf03ebdf7ec47997e9718d66")):
        require(jar.sha==sha,"Unknown Veil")
        row=inspect_jar(jar,TARGET)
        require({"embeddium","celeritas"}<={x["id"] for x in row["dependencies"] if x["kind"]=="incompatible"},
                "Conflict changed")
        require(row["referenced_renderer_members"]==73,"New renderer ABI")
        print("Veil",row["ids"]["veil"][1],"declares Embeddium/Celeritas conflicts, 73 external renderer members")


if __name__=="__main__":verify(*(Path(x).resolve() for x in sys.argv[1:]))
