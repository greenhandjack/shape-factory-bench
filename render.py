"""Pixel observation shared by agent and web dashboard."""
import io,math
from PIL import Image,ImageDraw,ImageFont
from engine import LEVEL,DIR,LESSON
from task_catalog import EXTENSION, LAYER_TASKS

BG='#101923';PANEL='#1d2c39';INK='#eff5fa';MUTED='#a7bac8'
COLORS={'r':'#ff696d','b':'#61adff','u':'#d7dfe6'}
if LESSON in LAYER_TASKS:
    COLORS.update(u='#9daab6',w='#ffffff',c='#36dbd4',y='#f7d54d')
CELL=54;OX=42;OY=121
LABELS={'belt':'BELT','cut':'CUT','turn':'CW','red':'RED','blue':'BLUE',
        'red_fast':'RED+','blue_fast':'BLUE+','fuse':'FUSE','stack':'STACK'}
for paint in ('cyan','yellow','white'):
    LABELS[paint]=paint.upper()
    LABELS[paint+'_fast']=paint.upper()+'+'
def font(size):
    try:return ImageFont.truetype('DejaVuSans.ttf',size)
    except OSError:return ImageFont.load_default(size=size)

def icon(draw,x,y,code,r):
    for layer_i,layer in enumerate(code.split(':')):
        rad=r*(0.68**layer_i)
        for j in range(4):
            kind,color=layer[2*j:2*j+2]
            if kind=='-':continue
            start=math.pi+j*math.pi/2
            # NW, NE, SE, SW quadrants. Each sector is one quarter of a distinct silhouette.
            outline=[(x,y)]
            for i in range(21):
                theta=start+i*math.pi/40
                c,s=math.cos(theta),math.sin(theta)
                if kind=='R':length=rad/max(abs(c),abs(s))
                elif kind=='S':length=rad*(0.53+0.47*abs(math.cos(2*theta)))
                else:length=rad
                outline.append((x+length*c,y+length*s))
            draw.polygon(outline,fill=COLORS[color],outline='#293746')
def arrow(draw,x,y,d):
    dx,dy=DIR[d];a=(x+6*dx,y+6*dy)
    draw.polygon([a,(x-4*dx-5*dy,y-4*dy+5*dx),(x-4*dx+5*dy,y-4*dy-5*dx)],fill='#f7f9fb')
def label(draw,pos,txt,size=12,color=INK,anchor=None):
    draw.text(pos,txt,font=font(size),fill=color,anchor=anchor)

def append_panel(img, height):
    panel = Image.new('RGB', (img.width, img.height + height), BG)
    panel.paste(img)
    return panel, ImageDraw.Draw(panel)


def layer_panel(img, target, sample, origin):
    py = img.height
    panel, d = append_panel(img, 232)
    goal = target.split(':')
    actual = sample[1].split(':') if sample else []
    heading = f'{origin}   |   last delivery at tick {sample[0]}' if sample else f'{origin}   |   NO DELIVERY'
    label(d, (18, py+4), heading, 16)
    for y, title in [(py+83, 'ORDER'), (py+179, 'SAMPLE')]:
        label(d, (22, y), title, 16, INK, 'lm')
    for i in range(max(len(goal), len(actual))):
        x = 170 + i * 130
        label(d, (x, py+30), f'L{i+1}', 13, MUTED, 'mm')
        for layers, y in [(goal, py+83), (actual, py+179)]:
            d.rectangle((x-40, y-40, x+40, y+40), fill=PANEL)
            if i >= len(layers):
                label(d, (x,y), '-', 18, MUTED, 'mm')
                continue
            d.line((x-40,y,x+40,y), fill='#415160')
            d.line((x,y-40,x,y+40), fill='#415160')
            icon(d,x,y,layers[i],36)
    return panel


def device_guide(img):
    py = img.height
    panel, d = append_panel(img, 154)
    label(d,(18,py+2),'DEVICE GUIDE',15)
    for i,(name,code) in enumerate([('CIRCLE','Cu'*4),('SQUARE','Ru'*4),('STAR','Su'*4)]):
        x = 226+i*90
        icon(d,x,py+16,code,11)
        label(d,(x+15,py+16),name,11,MUTED,'lm')
    label(d,(18,py+45),'CUT',14)
    icon(d,82,py+57,'Rb'*4,15)
    label(d,(107,py+56),'to',12,MUTED,'lm')
    icon(d,151,py+57,'Rb----Rb',15)
    label(d,(192,py+56),'Keep screen-left half; arrow sets outlet only.',14,INK,'lm')
    label(d,(18,py+84),'TURN',14)
    icon(d,82,py+96,'Rb----Rb',15)
    label(d,(107,py+95),'to',12,MUTED,'lm')
    icon(d,151,py+96,'RbRb----',15)
    label(d,(192,py+95),'Clockwise on screen.',14,INK,'lm')
    label(d,(18,py+124),'STACK facing E',14)
    label(d,(165,py+124),'west input = bottom    |    north input = top    |    output to east',14)
    return panel


def window_index(f, tick):
    if len(f.targets) <= 1:
        return None
    warm, span = LEVEL['warmup'], LEVEL['window']
    index = 0 if tick <= warm else (tick - warm - 1) // span
    return min(index, len(f.targets) - 1)


def frame(f,focus=None,report=None,sample=None,*,layer_view=True):
    width=OX+CELL*LEVEL['width']+20
    # The status strip, stage counter and last delivery need space even on narrow maps.
    if LESSON in EXTENSION:
        width=max(width,780)
    img=Image.new('RGB',(width,OY+CELL*LEVEL['height']+36),BG)
    d=ImageDraw.Draw(img);target=f.target
    advanced=LESSON in LAYER_TASKS
    expanded = advanced and layer_view
    # Ordinary orders repeat one target internally but still need layer previews.
    windowed = 'window_targets' in LEVEL and f.commissioned is None
    label(d,(16,10),'ORDER' if advanced else f'BASIC  {LESSON}' if LESSON else 'SPLIT CROWN',23)
    if windowed:
        label(d,(16,45),f'{len(f.targets)} windows',16,MUTED)
        for i,tg in enumerate(f.targets):
            x=150+i*118
            icon(d,x,45,tg,24)
            label(d,(x,78),f'W{i+1}',12,MUTED,'mm')
    elif advanced:
        layers=target.split(':')
        label(d,(16,45),f'{len(layers)} layers',16,MUTED)
        for i,layer in enumerate(layers,1):
            x=83+i*64
            icon(d,x,45,layer,24)
            label(d,(x,78),f'L{i}',12,MUTED,'mm')
    elif ':' in target:
        label(d,(16,47),'ORDER   bottom  +  top',14,MUTED)
        bot,top=target.split(':');icon(d,252,45,bot,21);icon(d,318,45,top,21)
        label(d,(252,74),'BASE',10,MUTED,'mm');label(d,(318,74),'TOP',10,MUTED,'mm')
    else:
        label(d,(16,47),'ORDER   single layer',14,MUTED)
    if advanced:
        for i,(symbol,name) in enumerate([('u','RAW'),('w','WHITE'),('c','CYAN'),('y','YELLOW'),('r','RED'),('b','BLUE')]):
            x=18+i*90
            d.rectangle((x,89,x+10,99),fill=COLORS[symbol])
            label(d,(x+15,87),name,10,MUTED)
    target_x=425 if advanced else 392
    info_x=490 if advanced else 470
    if not windowed:
        icon(d,target_x,45,target,25);label(d,(target_x,74),'DELIVER',10,MUTED,'mm')
    tick_label = 'LIVE TICK' if expanded else 'TICK'
    label(d,(info_x,15),f'{tick_label}  {f.tick:04d}',18);label(d,(info_x,43),f'BUILD  {f.cost} / {LEVEL["budget"]}',16,MUTED)
    good=sum(part==(f.target_for_tick(t) if windowed else target) for t,part in f.deliveries)
    label(d,(info_x,68),f'GOOD {good}   WRONG {len(f.deliveries)-good}',13,MUTED)
    if 'next_target' in LEVEL:
        old=f.commissioned
        count=sum(f.layout.get(p)!=old.get(p) for p in f.layout.keys()|old.keys()) if old is not None else 0
        stage='ORDER 1 / 2' if old is None else f"ORDER 2   EDIT {count}/{LEVEL['retool_limit']}"
        label(d,(565,89),stage,12)
    if 'max_changed_cells' in LEVEL:
        label(d,(565,89),f"EDITED {f.changed_cells()} / {LEVEL['max_changed_cells']} cells",12)
    if f.deliveries:
        icon(d,width-41,45,f.deliveries[-1][1],18)
        label(d,(width-41,76),'LAST',10,MUTED,'mm')
    for x in range(LEVEL['width']):label(d,(OX+(x+.5)*CELL,OY-13),str(x),13,MUTED,'mm')
    for y in range(LEVEL['height']):
        label(d,(OX-17,OY+(y+.5)*CELL),str(y),13,MUTED,'mm')
        for x in range(LEVEL['width']):
            p=x,y;l=OX+x*CELL;t=OY+y*CELL;cx=l+CELL//2;cy=t+CELL//2
            fill=PANEL if (x+y)%2==0 else '#1b2935'
            if p in f.sources:fill='#225954'
            elif p==f.hub:fill='#684d28'
            elif p in f.fixed:fill='#36424a'
            elif p in f.layout:fill='#436079' if p not in f.jams else '#893e44'
            d.rounded_rectangle((l+1,t+1,l+CELL-2,t+CELL-2),4,fill=fill)
            if p in f.sources:
                direction,shape=f.sources[p];icon(d,cx,cy-3,shape,13)
                if advanced:
                    period=f.source_periods.get(p)
                    label(d,(cx-9,cy+17),f'IN/{period}' if period else 'IN',10,INK,'mm');arrow(d,cx+10,cy+17,direction)
                else:
                    label(d,(cx,cy+17),'IN',10,INK,'mm');arrow(d,cx+17*DIR[direction][0],cy+17*DIR[direction][1],direction)
            elif p==f.hub:label(d,(cx,cy),'HUB',14,INK,'mm')
            elif p in f.fixed:
                for off in (0,10,20):d.line((l+9+off,t+36,l+21+off,t+13),fill='#64727a',width=2)
            elif p in f.layout:
                k,dr=f.layout[p];label(d,(cx,cy-12),LABELS[k],11,INK,'mm');arrow(d,cx+10,cy+8,dr)
                item=f.out.get(p)
                if item:icon(d,cx-11,cy+8,item[1],8)
    label(d,(OX,OY+CELL*LEVEL['height']+9),'IN = fixed raw feed     HUB = delivery     stripes = blocked     triangle = output direction',12,MUTED)
    if expanded and focus == f.hub and 'upgrade_sites' not in LEVEL:
        l=OX+CELL*focus[0];t=OY+CELL*focus[1]
        d.rectangle((l,t,l+CELL-1,t+CELL-1),outline='#ffd166',width=3)
        last=f.deliveries[-1] if f.deliveries else None
        if windowed:
            wi=window_index(f,last[0]) if last else 0
            img=layer_panel(img,f.targets[wi],last,f'HUB / LIVE / W{wi+1}')
        else:
            img=layer_panel(img,target,last,'HUB / LIVE')
    elif focus is not None or report is not None:
        panel=Image.new('RGB',(width,img.height+112),BG);panel.paste(img);py=img.height;img=panel
        d=ImageDraw.Draw(img)
        if focus is not None:
            pos=tuple(focus);l=OX+CELL*pos[0];t=OY+CELL*pos[1]
            d.rectangle((l,t,l+CELL-1,t+CELL-1),outline='#ffd166',width=3)
            label(d,(18,py+8),f'INSPECT   ({pos[0]}, {pos[1]})',17)
            samples=[('REAR / IN',f.inbox.get((pos,0))),('SIDE',f.inbox.get((pos,1))),
                     ('OUT',f.out.get(pos,(None,None))[1])]
            if pos in f.sources:
                period=f.source_periods.get(pos)
                samples=[(f'FEED / {period} ticks' if period else 'FEED',f.sources[pos][1])]
            if pos==f.hub:samples=[('LAST',f.deliveries[-1][1] if f.deliveries else None)]
            if advanced and pos==f.hub and 'upgrade_sites' not in LEVEL:
                if windowed:
                    samples += [(f'W{i+1} GOAL',tg) for i,tg in enumerate(f.targets)]
                else:
                    samples += [(f'GOAL L{i}',layer) for i,layer in enumerate(target.split(':'),1)]
            for i,(name,item) in enumerate(samples):
                xx=200+i*105 if advanced and pos==f.hub else 220+i*135
                label(d,(xx,py+13),name,12,MUTED,'mm')
                if item:icon(d,xx,py+66,item,31)
                else:label(d,(xx,py+65),'empty',13,MUTED,'mm')
            if 'upgrade_sites' in LEVEL:
                # Give a native-resolution neighbourhood with fresh coordinate axes.
                x0=max(0,min(pos[0]-4,LEVEL['width']-9))
                y0=max(0,min(pos[1]-3,LEVEL['height']-7))
                crop=img.crop((OX+x0*CELL,OY+y0*CELL,OX+(x0+9)*CELL,OY+(y0+7)*CELL))
                zoom=Image.new('RGB',(700,630),BG)
                zoom.paste(crop.resize((9*68,7*68),Image.Resampling.NEAREST),(48,32))
                zd=ImageDraw.Draw(zoom)
                for i in range(9):label(zd,(48+(i+.5)*68,17),str(x0+i),15,INK,'mm')
                for i in range(7):label(zd,(24,32+(i+.5)*68),str(y0+i),15,INK,'mm')
                zoom.paste(img.crop((0,py,700,py+112)),(0,516))
                img=zoom
        else:
            label(d,(18,py+6),'COLD TEST    '+('PASS' if report['passed'] else 'FAIL'),17)
            label(d,(18,py+38),f"Good / window   {report['correct']}       Wrong / window   {report['wrong']}",16)
            label(d,(18,py+69),f"Good / 100 ticks   {report['good_per_100_ticks']}       Build cost   {report['cost']}",16)
            if 'forecast_hits' in report:
                label(d,(250,py+6),f"Upgrade: {'PASS' if report['upgrade_passed'] else 'FAIL'}    Forecasts: {report['forecast_hits']} / {len(report['forecast'])}",16)
            if expanded:
                if windowed:
                    if sample:
                        wi=window_index(f,sample[0])
                        img=layer_panel(img,f.targets[wi],sample,f'COLD TEST / SCORED WINDOWS / W{wi+1}')
                    else:
                        img=layer_panel(img,f.targets[0],sample,'COLD TEST / SCORED WINDOWS / W1')
                else:
                    img=layer_panel(img,target,sample,'COLD TEST / SCORED WINDOWS')
    elif expanded and f.deliveries:
        last=f.deliveries[-1]
        if windowed:
            wi=window_index(f,last[0])
            img=layer_panel(img,f.targets[wi],last,f'HUB / LIVE / W{wi+1}')
        else:
            img=layer_panel(img,target,last,'HUB / LIVE')
    elif expanded and not f.layout:
        img=device_guide(img)
    b=io.BytesIO();img.save(b,'PNG');return b.getvalue()
