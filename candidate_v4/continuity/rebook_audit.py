"""Separate check of amendment bids against the interval enumeration."""
from collections import Counter
from continuity.audit import CODE, EXPRESS, catalog, require
from fleet_audit import SIDES


def distance(u,v):
    require(len(u)==len(v),"Changed length of booking")
    return sum(a!=b for a,b in zip(u,v))


def winners(book,base,local):
    """Enumerate every pair of compatible calendars; count the cost frontier."""
    first,a,b=base
    records=Counter()
    best=None
    keys=[]
    for prefix,aa in book["branch"]["A"].items():
        bb=book["branch"]["B"].get(prefix,{})
        if local and prefix!=first:
            continue
        shared=distance(first,prefix)
        right=[(word,qty,distance(b,word)) for word,qty in bb.items()]
        for wa,va in aa.items():
            if local and wa!=a:
                continue
            charged=shared+distance(a,wa)
            for wb,vb,fee in right:
                value=(min(va,vb),-(charged+fee))
                records[value]+=1
                if best is None or value>best:
                    keys=[]
                    best=value
                if value==best:
                    keys.append((prefix,wa,wb))
    if not best:
        return dict(optimal=None,least_changes=None,winners=[],legal_pairs=0,peak_prices={})
    return dict(optimal=best[0],least_changes=-best[1],winners=sorted(keys),legal_pairs=sum(records.values()),
                peak_prices={str(-fee):n for (volume,fee),n in sorted(records.items()) if volume==best[0]})


def token(req):
    lanes=tuple(req["load"] in ("BOTH",l) for l in SIDES)
    code=CODE[lanes]
    return EXPRESS[code,SIDES.index(req["rush"])] if req.get("rush") else code


def parts(cfg,manifest):
    return tuple("".join(token(manifest[b+str(k)])
                         for k in (range(cfg["review"]+1,cfg["lock"]+1) if b=="W"
                                   else range(cfg["lock"]+1,cfg["windows"]+1))) for b in ("W","A","B"))


def values(book,words):
    p,a,b=words
    return {branch:book["branch"][branch].get(p,{}).get(text) for branch,text in (("A",a),("B",b))}


def check_quotes(cfg,products,score,ledger,rows,paths):
    if "rebooking" not in ledger:
        require(not score["quotes"] and not score["passed"],"No quote can precede B17")
        return {}
    saved=ledger["rebooking"]
    source=(paths["W"][2][cfg["review"]:],paths["A"][2][cfg["lock"]:],paths["B"][2][cfg["lock"]:])
    require(parts(cfg,saved["filed"])==source,"Edited sealed schedule")
    schedules={q:saved["filed"].copy() for q in ("LOCAL","FULL")}
    for row in rows:
        r=row["request"]
        if row["result"].splitlines()[0]=="OK" and r["op"]=="revise":
            require(r["quote"]=="FULL" or r["slot"][0]=="B","LOCAL touched a frozen booking")
            schedules[r["quote"]][r["slot"]]=dict(load=r["load"],rush=r.get("rush"))
    other=catalog(dict(cfg,branches=cfg["amended"]),products)
    checks={}
    for q,manifest in schedules.items():
        offer=saved["offers"][q]
        require(offer["rows"]==manifest,"Offered schedule differs from accepted edits")
        word=parts(cfg,manifest)
        numbers=values(other,word)
        actual=None if None in numbers.values() else min(numbers.values())
        cost=sum(distance(x,y) for x,y in zip(source,word))
        certificate=winners(other,source,q=="LOCAL")
        winner=word in certificate["winners"]
        row=score["quotes"][q]
        require(row["changes"]==cost and row["guaranteed"]==actual and row["passed"]==winner,
                "Rebooking result disagrees with enumeration")
        require(all(row[k]==certificate[k] for k in ("optimal","least_changes")),"Incorrect revised benchmark")
        if actual is not None:
            require(numbers=={b:sum(c.values()) for b,c in row["confirmed"].items()},"Wrong physical quote totals")
        checks[q]=dict(legal_pairs=certificate["legal_pairs"],maximum=certificate["optimal"],
                       minimum_changes=certificate["least_changes"],guaranteed=actual,changes=cost,passed=winner)
    return checks
