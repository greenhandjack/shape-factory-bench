"""Image-only desk, calibration sheet and the two signed shipping calendars."""
import io
from PIL import Image, ImageDraw
from display import png, stamp
from fleet_display import AMBER, RED, TEAL
from game import SITES, TARGET
from lanes import LANES
from render import BG, INK, MUTED, PANEL, label
from continuity.shift import checkpoint, elapsed_summary

WIDTH=1060
DEEP="#132337"
LOAD={"LEFT":"L","RIGHT":"R","BOTH":"LR","NONE":"-"}


def sheet(s):
    c=s.cards[-1]
    img=Image.new("RGB",(940,540),BG)
    d=ImageDraw.Draw(img)
    def put(x,y,word,sz=19,color=INK):
        label(d,(x,y),word,sz,color)
    put(25,17,f"Commissioning    /    draft {len(s.cards)}    /    {c['plan']}",25)
    put(672,19,"APPROVED" if c["eligible"] else "NOT APPROVED",22,TEAL if c["eligible"] else RED)
    put(25,65,"Copy only. No production time or carts consumed.",17,MUTED)
    for i,(key,text) in enumerate([("meter","Meter reservation"),("cold","Cold quality"),("live","RIGHT W3")]):
        x=25+i*299
        d.rectangle((x,105,x+285,156),fill=PANEL)
        put(x+10,119,text,18)
        put(x+211,119,"PASS" if c["checks"][key] else "FAIL",18,TEAL if c["checks"][key] else RED)
    put(25,190,"Cold test    /    entire factory",22)
    put(466,190,"Live test    /    current stock",22)
    for x,headers in [(27,["Window","GOOD","OFF"]),(465,["Window","L good","L off","R good","R off"])]:
        for i,header in enumerate(headers):
            put(x+i*(126 if x==27 else 91),243,header,16,MUTED)
    for i in range(3):
        y=279+i*55
        for x,w in ((25,399),(463,452)):
            d.rectangle((x,y,x+w,y+45),fill=PANEL)
        g,b=c["cold"][i]
        put(35,y+9,str(i+1))
        put(161,y+9,str(g))
        put(287,y+9,str(b),19,RED if b else TEAL)
        put(474,y+9,"W"+str(i+1))
        line=c["live"][i]
        for j,n in enumerate(line["LEFT"]+line["RIGHT"]):
            put(567+j*91,y+9,str(n),19,INK if j%2==0 else (RED if n else TEAL))
    put(25,470,"OFF = off-spec pieces.   L / R = LEFT / RIGHT.   Check M2 before installing.",17,MUTED)
    put(25,501,"The live test keeps current input bins and ignores future notices.",16,MUTED)
    return img


def board(s):
    cfg=s.config
    game=s.current
    img=Image.new("RGB",(WIDTH,854),BG)
    d=ImageDraw.Draw(img)
    def put(x,y,word,sz=18,color=INK):
        label(d,(x,y),word,sz,color)
    def center(x,y,word,sz=18,color=INK):
        label(d,(x,y),word,sz,color,"mm")
    put(20,12,"NORTHPORT   /   "+{"W":"Common","A":"Plan A","B":"Plan B"}[s.phase],23)
    put(375,13,f"NEXT   {s.slot}",23,TEAL)
    put(664,17,f"Draft {game.draft or '-'}     Installed {game.plan or '-'}     +{s.elapsed} ticks",17)
    for i,(letter,cell) in enumerate(SITES.items()):
        x=18+i*171
        d.rectangle((x,58,x+161,118),fill=PANEL)
        put(x+10,63,f"{letter}    {cell}",17)
        if letter in cfg["tags"]:
            put(x+10,90,"Group "+("I" if cfg["tags"][0]==letter else "II"),17,AMBER)
    for i,lane in enumerate(LANES):
        x=18+i*513
        d.rectangle((x,130,x+503,260),fill=PANEL)
        put(x+12,139,f"{lane}    /    set to {game.docks[lane]}",19)
        ink=cfg["stamps"][lane]
        stamp(d,x+67,198,ink,AMBER)
        stamp(d,x+190,198,"DIAMOND" if ink=="RING" else "RING","#9aadc1")
        center(x+67,240,"ISSUED",15)
        center(x+190,240,"WATERMARK",15,MUTED)
        items=[r for r in game.receipts if r[1]==lane]
        wrong=sum(p!=TARGET for _,_,p,_,_ in items)
        mis=sum(a!=b for _,_,_,a,b in items)
        put(x+276,143,f"Credited   {game.credited[lane]}",21,TEAL)
        put(x+276,181,f"Shipped   {len(items)}",17)
        put(x+276,216,f"Off-spec {wrong}   Misroute {mis}",16,RED if wrong or mis else INK)
    put(20,274,f"Free carts    {game.remaining} / {cfg['fleet']}",21,TEAL)
    rush=("USED" if game.express_used else "1 AVAILABLE") if s.commissioned else "NOT ISSUED"
    put(292,275,"Express    "+rush,19,AMBER)
    put(672,278,"Carts in transit    /    available from",16,MUTED)
    if not game.away:
        put(20,317,"All carts at depot",17,MUTED)
    for i,trip in enumerate(sorted(game.away,key=lambda t:t["due"])):
        put(20+256*i,316,f"W{trip['due']}   {trip['lane']} / {trip['dock']}"+(" *" if trip["rush"] else ""),17)
    d.line((18,352,1040,352),fill=MUTED)
    put(20,365,"Cumulative minimum",17)
    put(268,365,"LEFT",17,MUTED)
    put(367,365,"RIGHT",17,MUTED)
    for i,(w,left,right) in enumerate(cfg["checkpoints"]):
        y=396+i*30
        put(20,y,f"W{w} end",17)
        met=checkpoint(cfg,game,w)
        if met is not None:
            put(142,y,"MET" if met else "MISSED",16,TEAL if met else RED)
        put(268,y,str(left))
        put(367,y,str(right))
    put(544,365,"Return delay    /    windows",17)
    for i,(dock,delay) in enumerate(cfg["return_after"].items()):
        put(544+(i%2)*220,396+(i//2)*30,f"{dock}   +{delay}",17)
    if s.commissioned:
        put(544,456,f"EXPRESS   +{cfg['rush_after']}    (one cart)",17,AMBER)
    header="Dispatch calendar    |    L + R = both"
    if s.commissioned:
        header+="     * Express       Gold double frame = BOTH required"
    put(20,506,header,17)
    for w in range(1,cfg["windows"]+1):
        x=89+(w-1)*56
        center(x+25,550,str(w),17,INK if w==game.window else MUTED)
    for row,phase in enumerate(("W","A","B")):
        y=567+row*58
        if phase!="W" and not s.commissioned:
            continue
        center(48,y+25,phase,21,TEAL if s.phase==phase else INK)
        state=s.common if phase=="W" else s.copies.get(phase)
        first,last=(1,cfg["lock"]) if phase=="W" else (cfg["lock"]+1,cfg["windows"])
        for w in range(first,last+1):
            x=89+(w-1)*56
            joint=w in cfg["branches"].get(phase,[])
            d.rectangle((x,y,x+50,y+48),fill=("#45391b" if joint else PANEL))
            if joint:
                for a in (0,4):
                    d.rectangle((x+a,y+a,x+50-a,y+48-a),outline=AMBER,width=2)
            if state and w<=len(state.history):
                trip=state.history[w-1]
                code=LOAD[trip["load"]]
                if trip["rush"]:
                    letter=trip["rush"][0]
                    code=code.replace(letter,letter+"*")
                center(x+25,y+24,code,16,RED if joint and trip["load"]!="BOTH" else INK)
            elif s.slot==phase+str(w):
                center(x+25,y+24,"GO",15,TEAL)
            elif joint:
                center(x+25,y+24,"LR",16,AMBER)
    if s.commissioned:
        for i,b in enumerate(cfg["branches"]):
            st=s.copies.get(b)
            if st:
                data=elapsed_summary(st)
                label_text=f"L {st.credited['LEFT']}   R {st.credited['RIGHT']}    Total {sum(st.credited.values())}"
                put(95,637+i*58,label_text+f"    Off {data['wrong']}    Misroute {data['misrouted']}",16)
        if s.copies:
            put(608,579,"Shared W9     L %d    R %d"%tuple(s.common.credited[l] for l in LANES),17)
        put(20,745,"W1 to W9 shared.  Each plan starts W10 with the same W9 stock, carts, credit and voucher status.",16,MUTED)
    else:
        put(23,644,"Trial dispatch   /   W1 to W6",20)
        put(23,687,"W6 checks quantity, destination and quality. Only a failed trial may restart.",17,MUTED)
    if game.history:
        last=game.history[-1]
        put(20,782,f"Last W{last['window']}    /    total produced, including isolated batches",16,MUTED)
        for i,lane in enumerate(LANES):
            put(20+i*430,811,f"{lane}   {last['production'][lane]} total     {last['defects'][lane]} off-spec",19)
    else:
        put(20,790,"Check the manifest and the latest signed notices before dispatching.",18,MUTED)
    return img


def picture(s,req,ok):
    op=req.get("op") if isinstance(req,dict) else None
    if ok and op in ("inspect","scan","sample"):
        return png(s.current,req)
    if ok and op in ("map","test"):
        img=Image.open(io.BytesIO(png(s.current,req))).convert("RGB")
        d=ImageDraw.Draw(img)
        # The base layout also serves a construction task. Its lifetime counts
        # include stock from before the shift, unrelated to these shipping receipts.
        d.rectangle((480,0,img.width-90,85),fill=BG)
        label(d,(500,14),f"Shift +{s.elapsed} ticks    /    NEXT {s.slot}",19)
        label(d,(500,50),"Live production line    /    see dispatch board for credited shipments",17,MUTED)
    else:
        img=sheet(s) if (ok and op=="draft") else board(s)
    output=io.BytesIO()
    img.save(output,"PNG")
    return output.getvalue()
