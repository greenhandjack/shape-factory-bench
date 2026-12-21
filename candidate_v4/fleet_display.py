"""Only a rendered manifest is returned to the player."""
from PIL import Image, ImageDraw
from render import BG, INK, MUTED, PANEL, label
from game import SITES, TARGET
from lanes import LANES

AMBER, TEAL, RED = "#ffd779", "#58e5ce", "#ff928b"


def board(s):
    from display import stamp
    cfg = s.config
    k = s.window
    n = cfg["windows"]
    img = Image.new("RGB", (1000, 746), BG)
    draw = ImageDraw.Draw(img)

    def put(x, y, text, size=18, fill=INK):
        label(draw, (x,y), text, size, fill)

    phase = "CLOSED" if s.closed else ("SUBMIT" if k>n else f"NEXT W{k} / {n}")
    put(20, 13, f"Northport    |    +{s.elapsed} ticks    |    {phase}", 24)
    put(610, 18, f"Draft: {s.draft or '-'}     Installed: {s.plan or '-'}", 19)
    for i, (letter, cell) in enumerate(SITES.items()):
        x = 18+i*162
        draw.rectangle((x,58,x+153,119),fill=PANEL)
        put(x+9,63,f"{letter}   {cell}",17)
        if letter in cfg["tags"]:
            put(x+9,89, "Group " + ("I" if cfg["tags"][0]==letter else "II"),17,AMBER)
    for i, lane in enumerate(LANES):
        x = 18+i*486
        draw.rectangle((x,132,x+477,279),fill=PANEL)
        put(x+12,141,f"{lane}    /    routed to {s.docks[lane]}",19)
        ink=cfg["stamps"][lane]
        stamp(draw,x+60,207,ink,AMBER)
        stamp(draw,x+178,207,"DIAMOND" if ink=="RING" else "RING","#96a5bb")
        put(x+30,243,"ISSUED",15)
        put(x+124,243,"WATERMARK",15,MUTED)
        sent = [r for r in s.receipts if r[1]==lane]
        put(x+265,178,f"Credited    {s.credited[lane]}",20,TEAL)
        put(x+265,210,f"Shipped    {len(sent)}",16)
        put(x+265,241,f"Off-spec {sum(r[2]!=TARGET for r in sent)}   Misroute {sum(r[3]!=r[4] for r in sent)}",15)
    put(20,296,f"Free carts   {s.remaining} / {cfg['fleet']}",21,TEAL)
    put(254,296,"Express return   "+("USED" if s.express_used else "AVAILABLE"),19,AMBER)
    put(600,296,"Return windows (incl. trips after shift)",17,MUTED)
    for i,trip in enumerate(sorted(s.away,key=lambda t:t["due"])):
        x=20+243*i
        put(x,336,f"W{trip['due']}   {trip['lane']} / {trip['dock']}"+(" *" if trip["rush"] else ""),16)
    draw.line((18,372,980,372), fill=MUTED)
    put(20,387,"Cumulative minimum",18)
    put(270,387,"LEFT",17,MUTED)
    put(365,387,"RIGHT",17,MUTED)
    for i,(w,l,r) in enumerate(cfg["checkpoints"]):
        y=419+32*i
        put(20,y,f"W{w} end")
        if w<k:
            credited=s.history[w-1]["credited"]
            hit=credited["LEFT"]>=l and credited["RIGHT"]>=r
            put(142,y,"MET" if hit else "MISSED",16,TEAL if hit else RED)
        put(270,y,str(l))
        put(365,y,str(r))
    put(530,387,"Return delay (windows)",18)
    for i,(dock,duration) in enumerate(cfg["return_after"].items()):
        put(530+199*(i%2),419+32*(i//2),f"{dock}   +{duration}",17)
    put(530,483,f"EXPRESS   +{cfg['rush_after']}    (one cart)",17,AMBER)
    put(20,535,"Window / dispatched lane      * Express     |     Yellow frame = joint inspection",17)
    for w in range(1,n+1):
        x = 18+(w-1)*69
        joint = s.elapsed>=cfg["booking_at"] and w in cfg["joint"]
        color=TEAL if w==k else MUTED
        draw.rectangle((x,573,x+62,652),fill=PANEL,outline=AMBER if joint else None,width=3)
        label(draw,(x+31,596),f"W{w}",16,color,"mm")
        if w<k:
            row=s.history[w-1]
            load={"LEFT":"L","RIGHT":"R","BOTH":"LR","NONE":"-"}[row["load"]]
            label(draw,(x+31,629),load+("*" if row["rush"] else ""),17,INK,"mm")
        elif w==k:
            label(draw,(x+31,629),"NEXT",14,TEAL,"mm")
    if s.history:
        h=s.history[-1]
        put(20,672,f"Last W{k-1} production   |   pieces / off-spec (including isolated)",17,MUTED)
        for i,lane in enumerate(LANES):
            put(20+250*i,705,f"{lane}   {h['production'][lane]} / {h['defects'][lane]}",18)
    return img
