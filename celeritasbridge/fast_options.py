"""Opt-in, read-only FastChunkGen settings discovery. No game/worldgen class edits.

The local SHA-256 pin protects the observed copy against drift. It is NOT provenance or
an upstream binary approval; use only a known-good stock JAR from its publisher.
"""
from pathlib import Path
from struct import unpack_from
from .classfile import Member, require, instructions
from .jars import ROOT
from .modern_hooks import public

TARGET = "1.20.1-forge"
MOD = "fastchunkgen"
BASE = "com/misanthropy/fastchunkgen/"
CFG = BASE+"base/common/config/ConfigSystem"
THREADS = BASE+"base/ModuleEntryPoint"
CLIENT = BASE+"client/ClientSetup"
UI = BASE+"client/embeddium/"
PAGE = UI+"FastChunkGenPage"
AUTO = BASE+"opts/scheduling/common/Config$AutoSaveMode"
OLD = "me/jellysquid/mods/sodium/client/gui/options/"
LEGACY = "org/embeddedt/embeddium/api/OptionGUIConstructionEvent"
BUS = "org/taumc/celeritas/api/"
GUI = BUS+"OptionGUIConstructionEvent"
STRUCT = BUS+"options/structure/"
CONTROLLER = "org/embeddedt/embeddium/impl/gui/CeleritasVideoOptionsController"
RESOURCE = "celeritasbridge.fastchunkgen"
CONFIG = {"readBoolean":"(Ljava/lang/String;Z)Z", "readLong":"(Ljava/lang/String;J)J",
          "readString":"(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;",
          "write":"(Ljava/lang/String;Ljava/lang/Object;)V", "saveToDisk":"()V"}
VERSIONS = ("0.38","0.50")
FLAG = "REQUIRES_GAME_RESTART"


def schema():
    rows = {}
    for line in (ROOT/"celeritasbridge/fast-options.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"): continue
        row = line.split("|")
        require(len(row)==8 and row[1] not in rows, "Invalid FastChunkGen schema")
        rows[row[1]]=row
    return rows


def literal(cls,code,pos,op):
    if 2<=op<=8: return op-3
    if 9<=op<=10: return op-9
    if op==16:return unpack_from(">b",code,pos+1)[0]
    if op==17:return unpack_from(">h",code,pos+1)[0]
    if op not in (18,19,20):return None
    index = code[pos+1] if op==18 else unpack_from(">H",code,pos+1)[0]
    entry = cls.pool[index]
    if isinstance(entry,tuple):
        if entry[0] in (3,5):return entry[1]
        if entry[0]==8:return cls.word(entry[1])
    return None


def controls(page):
    """Recognize only a checked stock OptionFactory call, not a stray UTF-8/key in a JAR."""
    table = schema()
    code = page.need_method("build","()Lcom/google/common/collect/ImmutableList;")
    current = None
    args,ops,accepted = [],[],{}
    defaults = False
    for off,op in instructions(code):
        value = literal(page,code,off,op)
        ref = page.references.get(unpack_from(">H",code,off+1)[0]) if 178<=op<=185 else None
        if op==178 and ref==Member(THREADS,"defaultParallelism","I",9):defaults=True
        if isinstance(value,str) and value in table:
            require(not current and value not in accepted,"Overlapping or duplicate FastChunkGen option")
            current = table[value]
            args,ops=[],[]
            continue
        if op==184 and ref and ref.owner==UI+"OptionFactory" and ref.descriptor.startswith("(Ljava/lang/String;"):
            require(current and ref.name==current[2] and ref.descriptor.endswith(")L"+OLD+"OptionImpl;"),
                    "Unknown FastChunkGen key or option factory layout")
            _,key,kind,fallback,lo,hi,step,_=current
            nums = [x for x in args if isinstance(x,int)]
            if fallback.startswith("cpu"):
                require(defaults and any(x in (21,26,27,28,29) for x in ops), "Unknown CPU default")
            if kind=="bool":
                require(ref.descriptor.startswith("(Ljava/lang/String;Z)"), "Unknown Boolean shape")
                if fallback.startswith("cpu"):
                    require(nums==[int(fallback[-1]),1,0] and 161 in ops and 167 in ops, "Thread threshold drift")
                else:
                    require(nums==[int(fallback=="true")] and len(ops)==1, "Boolean default drift")
            elif kind in ("slider","sliderDisabledAtZero"):
                expected = ([] if fallback=="cpu" else [int(fallback)]) + ([] if kind=="sliderDisabledAtZero" else [int(lo)]) + [int(hi),int(step)]
                require(nums==expected and not any(153<=o<=171 for o in ops), "Numeric option drift: "+key)
            elif kind=="cycling":
                require([x for x in args if isinstance(x,str)]==["VANILLA","ENHANCED","PERIODIC"],
                        "Autosave choices changed")
            else:
                raise ValueError("Unsupported settings kind")
            accepted[key] = current
            current = None
            continue
        if current:
            if value is not None:args.append(value)
            ops.append(op)
    require(accepted and not current, "No complete FastChunkGen option calls")
    return list(accepted.values())


def inspect(stock):
    ids,meta = stock.metadata("forge")
    require(set(ids)=={MOD} and ids[MOD][1] in VERSIONS, "Only stock FastChunkGen 0.38/0.50 may be probed")
    for dep in meta.get("dependencies",{}).get(MOD,[]):
        require(not(dep["modId"] in {"sodium","rubidium"} and dep.get("mandatory")),
                "Hard renderer dependency needs more than a settings companion")
    client = stock.getclass(CLIENT)
    client.need_call("init","()V",Member(UI+"EmbeddiumCompat","register","()V",10))
    require(b"embeddium" in client.pool, "No Embeddium-only entry gate")
    # A linkage error must be recoverable in the original client. Never replace a fatal path.
    init = client.need_method("init","()V")
    invoke = [off for off,op in instructions(init) if op==184 and
              client.references[unpack_from(">H",init,off+1)[0]].owner==UI+"EmbeddiumCompat"]
    require(len(invoke)==1 and any(lo<=invoke[0]<hi and kind=="java/lang/Throwable"
            for lo,hi,kind in client.catches.get(("init","()V"),())), "Stock UI registration is not guarded")
    hook = stock.getclass(UI+"EmbeddiumCompat")
    require(LEGACY.encode() in hook.pool and GUI.encode() not in hook.pool, "Already native or unknown settings event")
    page = stock.getclass(PAGE)
    require(page.super_name==OLD+"OptionPage", "Stock add-on no longer uses legacy OptionPage")
    rows = controls(page)
    factory = stock.getclass(UI+"OptionFactory")
    require(FLAG.encode() in factory.pool and any(m.owner==CFG and m.name=="write" for m in factory.references.values()),
            "Unrecognized settings storage/restart policy")
    stock.getclass(UI+"OptionStore").need_call("save","()V",Member(CFG,"saveToDisk","()V",10))
    for name,desc in CONFIG.items():
        public(stock,CFG,name,desc,static=True)
    public(stock,THREADS,"defaultParallelism","I",field=True,static=True)
    if any(row[2]=="cycling" for row in rows):
        choices = {name for (name,_),(flags,_) in stock.getclass(AUTO).fields.items() if flags&0x4000}
        require(choices=={"VANILLA","ENHANCED","PERIODIC"}, "Autosave enum changed")
    return ids[MOD][1],rows


def local_profile(stock,target,expected):
    from .profiles import Profile
    require(target==TARGET and expected and stock.sha==expected, "FastChunkGen needs exact local SHA-256 + Forge 1.20.1")
    version,rows = inspect(stock)
    p = Profile(MOD,TARGET,MOD,version,stock.sha,"retain",
                "Experimental native options for the locally pinned legacy page; no worldgen changes.")
    return p,rows


def plan(profile,stock,renderer):
    confirmed,rows = local_profile(stock,profile.target,profile.sha)
    require(confirmed==profile,"FastChunkGen profile changed")
    require(OLD+"OptionPage.class" not in renderer.names and LEGACY+".class" not in renderer.names,
            "Renderer supplies a legacy options path; avoid duplicate registration")
    for name in renderer.names:
        if "/asm/legacy/" in name and name.endswith(".class"):
            require(BASE.encode() not in renderer.read(name), "Renderer now recognizes FastChunkGen; review first")
    public(renderer,GUI,"getPages","()Ljava/util/List;")
    public(renderer,GUI,"addPage","(L"+STRUCT+"OptionPage;)V")
    public(renderer,STRUCT+"OptionFlag",FLAG,"L"+STRUCT+"OptionFlag;",field=True,static=True)
    controller = renderer.getclass(CONTROLLER)
    require(any(x.owner==GUI and x.name=="BUS" for x in controller.references.values()) and
            any(x.owner==BUS+"eventbus/EventHandlerRegistrar" and x.name=="post"
                for x in controller.references.values()), "Celeritas no longer posts options pages here")
    return {}, {"stock_archive":True,"experimental_local_pin":True,"recognized_settings":len(rows),
                "requires_restart":True,"edits_to_world_generation":0}
