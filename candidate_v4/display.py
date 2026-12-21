import io
from PIL import Image, ImageDraw
from game import SITES, TARGET, acceptable
from engine import DIR
from render import BG, INK, MUTED, PANEL, frame, icon, label


def stamp(draw, x, y, kind, color):
    if kind == "RING":
        draw.ellipse((x-19,y-19,x+19,y+19), outline=color, width=7)
    else:
        draw.polygon([(x,y-22),(x+22,y),(x,y+22),(x-22,y)], fill=color)


def board(s):
    img = Image.new("RGB", (840, 480), BG)
    d = ImageDraw.Draw(img)
    label(d,(22,12),"Shift dispatch | operator board",26)
    label(d,(22,57),f"Shift +{s.elapsed} / 420      Dock: {s.dock}      Gate: "+("QUARANTINE" if s.opened is None else "SHIPPING"),19)
    label(d,(22,99),"Maintenance tags / physical asset register",20)
    for i,(letter,cell) in enumerate(SITES.items()):
        x=22+134*i
        d.rectangle((x,131,x+124,228),fill=PANEL)
        label(d,(x+12,140),letter,24)
        label(d,(x+11,172),str(cell),16)
        tag = next((j+1 for j,c in enumerate(s.config["tags"]) if c==letter), None)
        label(d,(x+11,198),"Group "+("I" if tag==1 else "II") if tag else "-",18)
    label(d,(24,253),"Waybill",20)
    other = "RING" if s.config["stamp"]=="DIAMOND" else "DIAMOND"
    stamp(d,68,317,s.config["stamp"],"#ffd779")
    stamp(d,153,317,other,"#576778")
    label(d,(42,350),"ISSUED",14);label(d,(124,350),"WATERMARK",13,MUTED)
    label(d,(282,255),"Sent to docks",19)
    label(d,(282,292),f"NORTH  {sum(dk=='NORTH' for _,_,dk,_ in s.shipped)}",18)
    label(d,(282,323),f"WEST    {sum(dk=='WEST' for _,_,dk,_ in s.shipped)}",18)
    label(d,(282,354),f"EAST     {sum(dk=='EAST' for _,_,dk,_ in s.shipped)}",18)
    label(d,(505,255),"Last production sample / layers",18)
    if s.line.deliveries:
        t,part=s.line.deliveries[-1]
        for i,layer in enumerate(part.split(":")):
            icon(d,547+i*88,321,layer,28)
        label(d,(506,360),f"Factory tick {t}",15,MUTED)
    label(d,(22,420),f"Draft: {s.draft or '-'}     Installed: {s.plan or '-'}     Isolated this shift: {len(s.quarantine)}",18)
    return img


def middle(part):
    if not part:
        return None
    layers=part.split(":")
    if len(layers)>1:
        return layers[1]
    return part if "S" in part else None


def scan(s):
    path=[]
    pos=(22,1)
    while pos!=s.line.hub:
        path.append(pos)
        dx,dy=DIR[s.line.layout[pos][1]]
        pos=pos[0]+dx,pos[1]+dy
    cols=7
    img=Image.new("RGB",(902,115+((len(path)+cols-1)//cols)*91),BG)
    d=ImageDraw.Draw(img)
    label(d,(15,9),f"Right line optical scan   |   shift +{s.elapsed}",23)
    label(d,(15,46),"Middle layer or star feed. Cell slots: rear / side / output. Dash: no corresponding layer.",16)
    label(d,(15,75),"Order middle layer",15)
    icon(d,185,83,TARGET.split(":")[1],17)
    for i,p in enumerate(path):
        x=11+(i%cols)*127;y=108+(i//cols)*91
        d.rectangle((x,y,x+120,y+79),fill=PANEL)
        label(d,(x+60,y+14),str(p),14,anchor="mm")
        parts=(s.line.inbox.get((p,0)),s.line.inbox.get((p,1)),s.line.out.get(p,(0,None))[1])
        for k,part in enumerate(parts):
            shape=middle(part);cx=x+22+38*k
            if shape: icon(d,cx,y+49,shape,16)
            else: label(d,(cx,y+49),"-",16,MUTED,"mm")
    return img


def split_board(s):
    img=Image.new("RGB",(880,492),BG)
    d=ImageDraw.Draw(img)
    label(d,(18,12),f"Northport dispatch   |   shift +{s.elapsed} / 420",24)
    for i,(letter,cell) in enumerate(SITES.items()):
        x=18+i*142
        d.rectangle((x,60,x+131,145),fill=PANEL)
        label(d,(x+8,66),f"{letter}   {cell}",16)
        tag=next((j+1 for j,v in enumerate(s.config["tags"]) if v==letter),0)
        label(d,(x+8,103),["-","Group I","Group II"][tag],19)
    for i,lane in enumerate(("LEFT","RIGHT")):
        x=18+i*430
        d.rectangle((x,169,x+416,432),fill=PANEL)
        label(d,(x+12,177),f"{lane} manifest    |    {s.docks[lane]}",19)
        typ=s.config["stamps"][lane]
        stamp(d,x+67,246,typ,"#ffd779")
        stamp(d,x+209,246,"RING" if typ=="DIAMOND" else "DIAMOND","#8495a6")
        label(d,(x+34,278),"ISSUED",15);label(d,(x+158,278),"WATERMARK",15,MUTED)
        delivered=[r for r in s.receipts if r[1]==lane]
        isolated=[r for r in s.scrap if r[1]==lane]
        gate="ISOLATION" if s.gates[lane] is None else "TO CUSTOMER"
        label(d,(x+12,317),f"Gate: {gate}",17)
        label(d,(x+12,353),f"Shipped: {len(delivered)}    off-spec: {sum(r[2]!=TARGET for r in delivered)}",17)
        label(d,(x+12,391),f"Isolated: {len(isolated)}    off-spec: {sum(r[2]!=TARGET for r in isolated)}",17)
    label(d,(18,453),f"Draft: {s.draft or '-'}     Installed: {s.plan or '-'}",18)
    return img


def samples(s):
    observed=s.sample()
    height=125+sum(45+len(counts)*72 for counts in observed.values())
    img=Image.new("RGB",(790,height),BG)
    d=ImageDraw.Draw(img)
    label(d,(18,12),f"Live shadow tray    |    shift +{s.elapsed+1} to +{s.elapsed+60}",23)
    label(d,(18,51),"Target, bottom to top:",17)
    for j,layer in enumerate(TARGET.split(":")):
        icon(d,236+77*j,60,layer,18)
    y=102
    for lane,counts in observed.items():
        label(d,(20,y),f"{lane}   |   sampled production",18);y+=40
        for part,n in sorted(counts.items()):
            d.rectangle((18,y,766,y+65),fill=PANEL)
            label(d,(40,y+30),f"{n} pieces",19,anchor="lm")
            for j,layer in enumerate(part.split(":")):
                icon(d,236+77*j,y+32,layer,24)
            y+=72
        y+=5
    return img


def png(s,req):
    op=req.get("op")
    if op=="map": return frame(s.line)
    if op=="inspect" and type(req.get("x"))==int and type(req.get("y"))==int:
        if 0<=req["x"]<27 and 0<=req["y"]<21:
            return frame(s.line,(req["x"],req["y"]))
    if op=="test":
        report,sample=s.line.cold_test()
        # Archived fixtures retain their original SF-013 label for byte-exact replay.
        if s.config.get("dispatch_cold_label"):
            report["passed"] = acceptable(report)
        return frame(s.line,report=report,sample=sample)
    if op=="scan": img=scan(s)
    elif op=="sample" and s.config["revision"]>=3 and s.plan and not s.closed and s.elapsed<60*s.config.get("windows",7):
        img=samples(s)
    elif s.config["revision"]==4:
        from fleet_display import board as fleet_board
        img=fleet_board(s)
    else: img=split_board(s) if s.config["revision"]>=2 else board(s)
    out=io.BytesIO();img.save(out,"PNG")
    return out.getvalue()
