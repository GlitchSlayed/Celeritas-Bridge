"""Read the *compiled* Forge subscription, not a screenshot, filename or guessed source path."""
import json
from .classfile import ClassFile, require
from .jars import ROOT

LEGACY = ("1.16.5-forge","1.18.2-forge")
MOD = "Lnet/minecraftforge/fml/common/Mod$EventBusSubscriber;"
BUS = "Lnet/minecraftforge/fml/common/Mod$EventBusSubscriber$Bus;"
SUB = "Lnet/minecraftforge/eventbus/api/SubscribeEvent;"
SETUP = "(Lnet/minecraftforge/fml/event/lifecycle/FMLClientSetupEvent;)V"
PREFIXES = ("org/embeddedt/embeddium/", "org/taumc/celeritas/")
KNOWN = {
    "1.16.5-forge":{"create":"3536025","flywheel":"3535459","version":"0.2.5"},
    "1.18.2-forge":{"create":"4371807","flywheel":"4341461","version":"0.6.8.a"}
}


def annotations(cls):
    """Decode JVM declaration annotations only, bounded by their own attribute length.
    Strings in unrelated constants or annotations do not establish registration.
    """
    data = cls.data
    def annotated(start,end):
        pos = start
        def read(n=2):
            nonlocal pos
            require(pos+n<=end,"Truncated annotation")
            val = data[pos] if n==1 else cls.u2(pos)
            pos+=n
            return val
        def value(depth):
            require(depth<24,"Excessive annotation nesting")
            tag = chr(read(1))
            if tag=="e":return cls.word(read()),cls.word(read())
            if tag=="s" or tag=="c":return cls.word(read())
            if tag=="[":return [value(depth+1) for _ in range(read())]
            if tag=="@":return item(depth+1)
            require(tag in "BCDFIJSZ","Unknown annotation element")
            return cls.pool[read()]
        def item(depth):
            typ = cls.word(read())
            result = {}
            for _ in range(read()):
                key = cls.word(read())
                require(key not in result, "Duplicate annotation field")
                result[key] = value(depth)
            return typ,result
        items = [item(0) for _ in range(read())]
        require(pos==end,"Malformed annotation")
        return items

    def attributes(pos):
        size = cls.u2(pos)
        pos+=2
        out = {}
        for _ in range(size):
            kind,length = cls.word(cls.u2(pos)),cls.u4(pos+2)
            pos+=6
            require(pos+length<=len(data),"Attribute outside class")
            if kind in ("RuntimeVisibleAnnotations","RuntimeInvisibleAnnotations"):
                for k,v in annotated(pos,pos+length):
                    require(k not in out,"Duplicate annotation")
                    out[k]=v
            pos+=length
        return pos,out

    pos = cls.tail+8+2*len(cls.interfaces)
    methods = {}
    for is_method in (False,True):
        count = cls.u2(pos)
        pos+=2
        for _ in range(count):
            name,desc = cls.word(cls.u2(pos+2)),cls.word(cls.u2(pos+4))
            pos,ann = attributes(pos+6)
            if is_method:methods[(name,desc)] = ann
    pos,types = attributes(pos)
    require(pos==len(data),"Trailing class data")
    return types,methods


def evaluate(cls):
    types,methods=annotations(cls)
    matching = [name for (name,desc),ann in methods.items() if desc==SETUP and SUB in ann]
    if not matching:return None
    tag = types.get(MOD)
    bus,source = "unknown","no auto-subscriber"
    if tag is not None:
        choice = tag.get("bus",(BUS,"FORGE"))
        if isinstance(choice,tuple) and choice[0]==BUS and choice[1] in ("MOD","FORGE"):
            bus = choice[1]
            source = "explicit" if "bus" in tag else "Forge annotation default"
    static = all(cls.methods[(name,SETUP)][0]&9==9 for name in matching)
    state = "manual-registration-review"
    if tag is not None and not static:state = "auto-subscriber-method-review"
    elif tag is not None and bus=="FORGE":state="forge-bus-review"
    elif tag is not None and bus=="MOD":state="mod-bus-declared"
    return {"class":cls.name,"methods":matching,"static_public":static,"bus":bus,
            "bus_source":source,"declared_modid":(tag or {}).get("modid"),"state":state}


def probe(target,renderer):
    from .profiles import renderer_identity
    require(target in LEGACY,"Only Forge 1.16.5 / 1.18.2")
    version = renderer_identity(renderer,target)
    findings=[]
    for name in sorted(renderer.names):
        if not name.startswith(PREFIXES) or not name.endswith(".class"):continue
        data = renderer.read(name)
        if SETUP.encode() not in data or b"flywheel" not in data.lower():continue
        row = evaluate(renderer.getclass(name[:-6]))
        if row:findings.append(row)
    return {"target":target,"renderer_sha256":renderer.sha,"renderer_version":version,
            "mode":"read-only","runtime_verified":False,"findings":findings,
            "state":"review" if any(x["state"]!="mod-bus-declared" for x in findings) else
                    "declared" if findings else "unresolved",
            "pack_pairs":pairs(target),
            "scope":"Static annotation check only. Verify manual registration, version gating, mod ownership "
                    "and one real client initialization before changing either event bus. No hooks installed."}


def pairs(target):
    pair=KNOWN[target]
    matches=[]
    for row in json.loads((ROOT/"docs/pack-snapshots.json").read_text()):
        if row["target"]!=target:continue
        observed = {x["project"]:x["identity"].rsplit(":",1)[-1] for x in row["leads"]}
        if all(observed.get(k)==pair[k] for k in ("create","flywheel")):
            matches.append(row["name"]+" "+row["version"])
    return {**pair,"editions":matches}
