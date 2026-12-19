#!/usr/bin/env python3
"""Celeritas Bridge: conservative Celeritas client profiles. No dependencies beyond Python 3.11+."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from zipfile import BadZipFile
from celeritasbridge.audit import audit
from celeritasbridge.classfile import Refused
from celeritasbridge.jars import Jar, TARGETS, UPSTREAM
from celeritasbridge.profiles import PROFILES, renderer_identity
from celeritasbridge.packscan import inventory, scan_folder, scan_archive, brief
from celeritasbridge import wheels,fast_options,legacy
from celeritasbridge.survey import survey,drift
from celeritasbridge.staging import build, check_head


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("targets", help="Show supported build nodes and reviewed add-on profiles")
    sub.add_parser("latest", help="Compare reviewed commit with official stonecutter HEAD; no build")
    a = sub.add_parser("audit", help="Offline, read-only static inspection. Exit 2 for unknown/unreviewed addons.")
    a.add_argument("target", choices=TARGETS)
    a.add_argument("addons", type=Path, nargs="+")
    a.add_argument("--renderer", type=Path, help="Optional current renderer for additional member comparison")
    i = sub.add_parser("inventory", help="Offline: official pack list, .mrpack/manifest, or installed mods directory")
    i.add_argument("target", choices=TARGETS)
    i.add_argument("path", type=Path)
    s = sub.add_parser("instance",help="Read-only ZIP or folder; summarize exact profiles, renderer conflicts and nested Flywheel")
    s.add_argument("target",choices=TARGETS)
    s.add_argument("path",type=Path)
    s.add_argument("--full",action="store_true",help="Include every nested JAR record")
    w = sub.add_parser("wheels", help="Read-only nested Flywheel and Colorwheel preflight")
    w.add_argument("target", choices=TARGETS)
    w.add_argument("folder", type=Path)
    w.add_argument("--renderer", type=Path, help="Optional exact local Celeritas build to check backend linkage")
    q = sub.add_parser("survey",help="Rank integration leads in reviewed edition snapshots")
    q.add_argument("target",choices=TARGETS,nargs="?")
    d = sub.add_parser("drift",help="Compare an updated local pack index to a reviewed edition; exit 2 for drift")
    d.add_argument("edition",help="The local label from docs/pack-snapshots.json, e.g. atm10.json")
    d.add_argument("path",type=Path)
    g = sub.add_parser("legacy",help="Inspect older Forge Flywheel-related client setup annotations")
    g.add_argument("target",choices=legacy.LEGACY)
    g.add_argument("renderer",type=Path)
    f = sub.add_parser("fastchunkgen",help="Read-only: check a trusted local Forge 1.20.1 FastChunkGen JAR for the experimental UI")
    f.add_argument("jar",type=Path)
    b = sub.add_parser("build", help="Build selected official Celeritas source, bridge and staged derivatives")
    b.add_argument("target", choices=TARGETS)
    b.add_argument("addons", type=Path, nargs="*", help="Exact stock addons, not the whole instance")
    b.add_argument("--out", type=Path, required=True, help="A NEW non-live directory")
    b.add_argument("--wheel-mods",type=Path,help="Opt in to native Flywheel handoff for a disposable NeoForge 1.21.1 input directory")
    b.add_argument("--fastchunkgen",type=Path,help="Experimental native settings for a trusted FastChunkGen 0.38 or 0.50")
    b.add_argument("--fastchunkgen-sha256",help="Local SHA-256 of that exact stock file; not publisher verification")
    args = p.parse_args(argv)
    status = 0
    if args.command == "targets":
        data = {"upstream":UPSTREAM, "nodes":{k:{**v, "profiles":[p.key for p in PROFILES if p.target == k]} for k,v in TARGETS.items()}}
        data["nodes"][wheels.TARGET]["optional_handoff"]="--wheel-mods"
        data["nodes"][fast_options.TARGET]["optional_settings"]="--fastchunkgen + --fastchunkgen-sha256"
        data["runtime_verified"]=False
        for key,node in data["nodes"].items():
            node["profiles"]=sorted(set(node["profiles"]))
            node["inputs"]=[{"key":p.key,"mod":p.mod,"version":p.version,
                             "sha512" if len(p.sha)==128 else "sha256":p.sha,"action":p.action,
                             "scope":p.rationale} for p in PROFILES if p.target==key]
    elif args.command=="survey":
        data=survey(args.target)
    elif args.command=="drift":
        data=drift(args.edition,args.path)
        status=2 if data["review_required"] else 0
    elif args.command=="legacy":
        data=legacy.probe(args.target,Jar(args.renderer))
        status=0 if data["state"]=="declared" else 2
    elif args.command == "fastchunkgen":
        stock=Jar(args.jar)
        v,rows = fast_options.inspect(stock)
        data={"version":v,"sha256":stock.sha,"target":fast_options.TARGET,"experimental":True,
              "runtime_verified":False,"recognized_settings":[row[1] for row in rows],
              "scope":"Structure only. Use a trusted stock JAR. Local hash is not publisher verification."}
    elif args.command == "inventory":
        data = scan_folder(args.target,args.path) if args.path.is_dir() else inventory(args.target,args.path)
        status = 2 if data.get("errors") else 0
    elif args.command=="instance":
        report=scan_folder(args.target,args.path) if args.path.is_dir() else scan_archive(args.target,args.path)
        data=report if args.full else brief(report)
        status = 2 if report["errors"] else 0
    elif args.command == "wheels":
        data, candidate = wheels.preflight(args.target,args.folder)
        if candidate and args.renderer:
            render = Jar(args.renderer)
            renderer_identity(render,args.target)
            data["local_backend"], _ = wheels.verify_backend(render,candidate,"neoforge")
            data["provenance"]="local reference, not certified; build checks official HEAD"
        status = 2 if data["blockers"] else 0
    elif args.command == "latest":
        data = {"current":check_head()}
    elif args.command == "audit":
        data, blocked = audit(args.target, args.addons, Jar(args.renderer) if args.renderer else None)
        status = 2 if blocked else 0
    else:
        data = build(args.target, args.addons, args.out.absolute(), args.wheel_mods, args.fastchunkgen, args.fastchunkgen_sha256)
    print(json.dumps(data,indent=2))
    return status


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Refused, BadZipFile, OSError, KeyError, IndexError, ValueError, TypeError, AttributeError, subprocess.CalledProcessError) as exc:
        print(f"Celeritas Bridge stopped: {exc}", file=sys.stderr)
        sys.exit(1)
