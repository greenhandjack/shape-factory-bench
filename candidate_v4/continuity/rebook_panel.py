"""The filed and edited reservations share one visual timeline."""
import io
from PIL import Image, ImageDraw
from fleet_display import AMBER, RED, TEAL
from render import BG, PANEL, INK, MUTED, label
from continuity.panel import LOAD
from continuity.rebook import project


def mark(row):
    text=LOAD[row["load"]]
    if row["rush"]:
        side=row["rush"][0]
        text=text.replace(side,side+"*")
    return text


def quote_image(game):
    cfg=game.config
    q=game.active
    quote=project(game,q)
    copy=game.offers[q]
    img=Image.new("RGB",(1120,926),BG)
    d=ImageDraw.Draw(img)
    def put(x,y,text,sz=17,color=INK):
        label(d,(x,y),text,sz,color)
    def center(x,y,text,sz=18,color=INK):
        label(d,(x,y),text,sz,color,"mm")

    put(21,12,"NORTHPORT   /   J2    "+q,24)
    put(431,15,"CLOSED" if game.closed else "EDIT    /    B only" if q=="LOCAL" else "EDIT    /    all rows",20,TEAL)
    put(808,17,f"Changed rows    {quote['fee']}",19,AMBER)
    line=game.qualified
    returns="   ".join("W"+str(w) for w in sorted(t["due"] for t in line.away))
    put(21,58,f"W6 end    L {line.credited['LEFT']}   R {line.credited['RIGHT']}     |     Free {line.remaining} of {cfg['fleet']}     |     Returns {returns}",18)
    put(21,89,"Return:  L +3     R +5     Express +2 (one per plan)        * follows the expedited side",16,MUTED)

    def x(w):
        return 141+(w-7)*86
    for w in range(7,18):
        center(x(w)+39,144,str(w),19)
    d.line((394,126,394,654),fill=MUTED,width=2)
    def matrix(y,rows,cal,editing):
        put(22,y+7,"W" if editing else "W   Filed",19)
        for j,b in enumerate(("W","A","B")):
            top=y+j*47
            if b!="W":
                put(22,top+7,b,19)
            locked=editing and q=="LOCAL" and b!="B"
            if locked:
                put(53,top+9,"LOCK",14,MUTED)
            for w in (range(7,10) if b=="W" else range(10,18)):
                key=b+str(w)
                left=x(w)
                joint=w in cal.get(b,())
                text=mark(rows[key])
                changed=editing and key in quote["changes"]
                fill="#164136" if changed else PANEL
                d.rectangle((left,top,left+78,top+40),fill=fill)
                color=AMBER if editing else MUTED
                if joint:
                    for gap in (0,3):
                        d.rectangle((left+gap,top+gap,left+78-gap,top+40-gap),outline=color,width=2)
                ink=RED if editing and joint and rows[key]["load"]!="BOTH" else TEAL if changed else INK
                center(left+39,top+20,text,18,ink)
                if changed:
                    d.rectangle((left+10,top+32,left+68,top+34),fill=TEAL)

    put(23,133,"J1",19)
    matrix(175,game.filed,cfg["branches"],False)
    put(424,184,"Gray double frame   /   previous inspection",17,MUTED)
    put(146,238,"Original A and B plans",16,MUTED)
    put(146,281,"L + R = both       - = idle",16,MUTED)
    d.line((20,326,1097,326),fill=MUTED)
    put(23,346,"J2  /  "+q,19)
    put(422,349,"Gold double frame   /   BOTH required",17,AMBER)
    matrix(380,copy,cfg["amended"],True)
    put(147,435,"Underlined = edited",16,TEAL)
    put(147,485,"1 change per edited cell",16,MUTED)
    for w in range(7,18):
        center(x(w)+39,546,str(w),16,MUTED)
    for j,b in enumerate(("A","B")):
        row=quote["branches"][b]
        y=566+44*j
        put(21,y+7,b+"    FREE",17,MUTED)
        for w,count in enumerate(row["free"],7):
            d.rectangle((x(w),y,x(w)+78,y+36),fill=PANEL)
            center(x(w)+39,y+18,str(count),18,RED if count<0 else INK)
    put(22,663,"FREE = carts after dispatch. A negative value is a shortage. Invalid plans are forecasts only.",16,MUTED)
    d.line((20,700,1097,700),fill=MUTED)
    for xx,header in [(22,"Plan"),(130,"W9  L / R"),(320,"W17  L / R"),(510,"Total"),(630,"BOTH dates"),(831,"Vouchers"),(971,"Status")]:
        put(xx,713,header,16,MUTED)
    for j,b in enumerate(("A","B")):
        row=quote["branches"][b]
        y=748+j*41
        put(22,y,b,18)
        for w,xx in ((9,130),(17,320)):
            term=row["deadlines"][str(w)]
            pair=term["credit"]
            put(xx,y,f"{pair['LEFT']} / {pair['RIGHT']}",18,INK if term["met"] else RED)
        put(510,y,str(row["total"]),18)
        put(630,y,"OK" if all(row["joint"].values()) else "MISSED",17,TEAL if all(row["joint"].values()) else RED)
        u=len(row["vouchers"])
        put(831,y,f"{u} / 1",18,INK if u<=1 else RED)
        put(971,y,"VALID" if row["valid"] else "CHECK",17,TEAL if row["valid"] else RED)
    d.rectangle((20,838,1097,909),fill=PANEL)
    for i,team in enumerate(("LOCAL","FULL")):
        info=quote if team==q else project(game,team)
        x0=35+i*530
        put(x0,856,team,19,TEAL if team==q else INK)
        quality="Floor  "+str(info["guaranteed"]) if info["valid"] else "CHECK"
        put(x0+103,856,quality,19,INK if info["valid"] else RED)
        put(x0+295,856,f"Changes  {info['fee']}",18)
    out=io.BytesIO()
    img.save(out,"PNG")
    return out.getvalue()
