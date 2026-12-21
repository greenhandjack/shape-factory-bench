"""Deterministic grid factory. Tick reads previous outputs, routes them, then starts jobs."""
import os
from collections import Counter
from task_catalog import ROOT, LAYER_TASKS, ORIGINAL, lesson_name, load_level

LESSON = lesson_name(os.environ.get('FACTORY_LESSON', ''))
if LESSON == ORIGINAL:
    LESSON = ''
LEVEL = load_level(LESSON)
SAVED_LAYOUT = {(x,y):(kind,direction) for x,y,kind,direction in LEVEL.get('saved_layout', [])}
DIR = {'N':(0,-1),'E':(1,0),'S':(0,1),'W':(-1,0)}
# price, processing delay; inputs are integral parts, not pre-rendered sprites.
SPECS = {'belt':(1,1),'turn':(2,1),'cut':(3,1),'red':(4,6),'blue':(4,6),
         'red_fast':(10,2),'blue_fast':(10,2),'fuse':(5,1),'stack':(6,1)}
DOUBLE = {'fuse','stack'}
INKS = {'red':'r','blue':'b','cyan':'c','yellow':'y','white':'w'}
if LESSON in LAYER_TASKS:
    for color in ('cyan','yellow','white'):
        SPECS[color] = (4,6)
        SPECS[color+'_fast'] = (10,2)

def process(kind, parts):
    base = parts[0].split(':')
    if kind == 'belt':
        return parts[0]
    if kind == 'stack':
        layers = base + parts[1].split(':')
        return ':'.join(layers) if len(layers)<=4 else None
    if kind == 'fuse':
        if len(base)!=1 or ':' in parts[1]: return None
        pairs = [(base[0][i:i+2],parts[1][i:i+2]) for i in range(0,8,2)]
        if any(a!='--' and b!='--' for a,b in pairs): return None
        return ''.join(b if a=='--' else a for a,b in pairs)
    result = []
    for layer in base:
        q=[layer[i:i+2] for i in range(0,8,2)]
        if kind == 'cut': q=[q[0],'--','--',q[3]]
        elif kind == 'turn': q=q[-1:]+q[:-1]
        else:
            ink=INKS[kind.removesuffix('_fast')]
            q=[piece[0]+ink if piece!='--' else '--' for piece in q]
        result.append(''.join(q))
    return ':'.join(result) if any(q!='--------' for q in result) else None

class Factory:
    def __init__(self,layout=None, *, commissioned=None):
        self.commissioned = commissioned
        self.target = LEVEL['next_target'] if commissioned is not None else LEVEL['target']
        self.targets = (list(LEVEL['window_targets'])
                        if 'window_targets' in LEVEL and commissioned is None
                        else [self.target] * LEVEL['windows'])
        self.supply = {(x,y): ranges for x,y,ranges in LEVEL.get('supply_windows', [])}
        self.layout=dict(SAVED_LAYOUT if layout is None else layout)
        self.sources={(x,y):(direction,part) for x,y,direction,part in LEVEL['sources']}
        self.source_periods={(x,y):period for x,y,period in LEVEL.get('source_periods',[])}
        self.hub=tuple(LEVEL['hub'])
        self.fixed=set(self.sources)|{self.hub}|set(map(tuple,LEVEL['rocks']))
        self.tick=0
        self.out={}     # cell -> (earliest transfer tick, part)
        self.inbox={}   # (cell, port) -> part
        self.deliveries=[]
        self.jams=set()

    @property
    def cost(self): return sum(SPECS[k][0] for k,_ in self.layout.values())

    def blueprint(self):
        return [[x,y,k,d] for (x,y),(k,d) in sorted(self.layout.items())]

    @classmethod
    def from_blueprint(cls, rows):
        if 'upgrade_sites' not in LEVEL:
            game = cls({})
            game.edit(rows)
            return game
        layout = {(x,y):(kind,d) for x,y,kind,d in rows}
        if len(layout) != len(rows) or layout.keys() != SAVED_LAYOUT.keys():
            raise ValueError('Blueprint must preserve all original machine positions')
        game = cls()
        game.edit([[x,y,*v] for (x,y),v in layout.items() if SAVED_LAYOUT[x,y] != v])
        return game

    @classmethod
    def start_session(cls):
        game = cls()
        if 'save_tick' in LEVEL:
            game.advance(LEVEL['save_tick'])
        return game

    def changed_cells(self):
        return sum(self.layout.get(cell) != SAVED_LAYOUT.get(cell)
                   for cell in self.layout.keys() | SAVED_LAYOUT.keys())

    def authorized_upgrade(self, x, y):
        if type(x) != int or type(y) != int or (x,y) not in LEVEL['upgrade_sites']:
            raise ValueError('Choose a listed upgrade site')
        kind, direction = SAVED_LAYOUT[x,y]
        self.edit([[x, y, kind + '_fast', direction]])

    def apply_submission_upgrade(self, request):
        if 'upgrade_count' not in LEVEL:
            self.authorized_upgrade(request['x'],request['y'])
            return
        letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:len(LEVEL['upgrade_sites'])]
        plan = request.get('plan')
        if not isinstance(plan,str):
            raise ValueError('Supply the two asset letters')
        plan = plan.strip().upper()
        if (len(plan) != LEVEL['upgrade_count'] or len(set(plan)) != len(plan)
                or any(letter not in letters for letter in plan)):
            raise ValueError('Choose two different listed assets')
        edits = []
        for letter in plan:
            x,y = LEVEL['upgrade_sites'][letters.index(letter)]
            kind,direction = SAVED_LAYOUT[x,y]
            edits.append([x,y,kind+'_fast',direction])
        self.edit(edits)

    def upgrade_assessment(self, forecast):
        # Each counterfactual starts with the same unmodified factory.
        expected = []
        score = self.score()
        for x, y in LEVEL['upgrade_sites']:
            if 'upgrade_count' in LEVEL and self.layout[x,y] == SAVED_LAYOUT[x,y]:
                continue
            alternative = Factory()
            alternative.authorized_upgrade(x, y)
            result = alternative.score()
            if 'upgrade_count' in LEVEL:
                expected.extend([sum(result['correct']),sum(result['wrong'])])
            else:
                windows = result['correct']
                if len(set(windows)) != 1:
                    raise ValueError("Single-site forecast requires a constant rate across windows")
                expected.append(windows[0])
        if 'upgrade_count' in LEVEL:
            expected.extend([sum(score['correct']),sum(score['wrong'])])
        hits = sum(a == b for a, b in zip(forecast, expected))
        return dict(score, upgrade_passed=score['passed'], forecast=list(forecast),
                    expected=expected, forecast_hits=hits,
                    passed=score['passed'] and hits == len(expected))

    def edit(self,edits):
        if not isinstance(edits,list) or len(edits)>104: raise ValueError('Use a list of at most 104 edits')
        draft=self.layout.copy()
        for row in edits:
            if not isinstance(row,list) or len(row) not in (3,4): raise ValueError('Expected [x,y,kind,dir] or [x,y,"remove"]')
            x,y,k=row[:3]
            if type(x)!=int or type(y)!=int or not(0<=x<LEVEL['width'] and 0<=y<LEVEL['height']) or (x,y) in self.fixed:
                raise ValueError(f'Unbuildable cell {(x,y)}')
            if len(row)==3 and k=='remove': draft.pop((x,y),None)
            elif len(row)==4 and k in SPECS and row[3] in DIR: draft[x,y]=(k,row[3])
            else: raise ValueError('Unknown machine or direction')
        if len(draft)>LEVEL.get('max_devices', LEVEL['width']*LEVEL['height']):
            raise ValueError('Device limit exceeded')
        if sum(SPECS[k][0] for k,_ in draft.values())>LEVEL['budget']:raise ValueError('Capital budget exceeded')
        if draft!=self.layout:self.__init__(draft, commissioned=self.commissioned)

    def commission(self):
        """Freeze a passing first order; subsequent cold starts use the replacement order."""
        if 'next_target' not in LEVEL or self.commissioned is not None or not self.score()['passed']:
            raise ValueError('Commission requires a passing first order')
        self.__init__(self.layout, commissioned=self.layout.copy())

    def advance(self,n):
        if type(n)!=int or not 0<=n<=500:raise ValueError('ticks must be 0..500')
        for _ in range(n):
            self.tick+=1;t=self.tick
            for p,(_,part) in self.sources.items():
                if p in self.supply and not any(start <= t <= end for start,end in self.supply[p]):
                    continue
                if (t-1) % self.source_periods.get(p,1) == 0:
                    self.out.setdefault(p,(t,part))
            moves=[]
            for p,(when,part) in sorted(self.out.items()):
                if when>t:continue
                direction=self.sources[p][0] if p in self.sources else self.layout[p][1]
                dx,dy=DIR[direction]; dest=(p[0]+dx,p[1]+dy)
                if dest==self.hub:
                    moves.append((p,None,part));continue
                if dest not in self.layout:continue
                kind,facing=self.layout[dest];fx,fy=DIR[facing]
                if kind in DOUBLE:
                    if (dx,dy)==(fx,fy): port=0
                    elif (dx,dy)==(-fy,fx):port=1
                    else:continue
                else:
                    if (dx,dy)==(-fx,-fy):continue
                    port=0
                key=(dest,port)
                if key not in self.inbox:
                    self.inbox[key]=part   # reserve; deterministic coordinate-order arbitration
                    moves.append((p,key,part))
            for p,key,part in moves:
                del self.out[p]
                if key is None:self.deliveries.append((t,part))
            self.jams.clear()
            for p,(kind,_) in self.layout.items():
                ports=[(p,0),(p,1)] if kind in DOUBLE else [(p,0)]
                if p in self.out or not all(k in self.inbox for k in ports):continue
                item=process(kind,[self.inbox[k] for k in ports])
                if item is None:self.jams.add(p);continue
                for key in ports:del self.inbox[key]
                self.out[p]=(t+SPECS[kind][1],item)

    def score(self):
        return self.cold_test()[0]

    def cold_test(self):
        score, run = self.cold_run()
        sample = run.deliveries[-1] if run.deliveries and run.deliveries[-1][0] > LEVEL['warmup'] else None
        return score, sample

    def target_for_tick(self, tick):
        if len(self.targets) == 1:
            return self.targets[0]
        warm, span = LEVEL['warmup'], LEVEL['window']
        index = 0 if tick <= warm else (tick - warm - 1) // span
        return self.targets[min(index, len(self.targets) - 1)]

    def cold_run(self):
        """Return the score and its exact simulation for host-side product audits."""
        run=Factory(self.layout, commissioned=self.commissioned)
        warm,span,count=LEVEL['warmup'],LEVEL['window'],LEVEL['windows']
        run.advance(warm+span*count)
        good=[0]*count;wrong=[0]*count
        for t,part in run.deliveries:
            if t>warm:
                bucket=(t-warm-1)//span
                (good if part==run.targets[bucket] else wrong)[bucket]+=1
        rate=sum(good)/(span*count)
        score = dict(passed=min(good)>=LEVEL['minimum'] and not any(wrong),correct=good,wrong=wrong,
                    cost=self.cost,devices=len(self.layout),good_per_100_ticks=round(rate*100,3),
                    good_per_100_ticks_per_cost=round(rate*100/self.cost,4) if self.cost else 0,
                    first_good=next((t for t,p in run.deliveries if p==run.target_for_tick(t)),None))
        if 'max_changed_cells' in LEVEL:
            score['changed_cells'] = self.changed_cells()
            score['passed'] = score['passed'] and score['changed_cells'] <= LEVEL['max_changed_cells']
        if 'upgrade_sites' in LEVEL:
            score['changed_cells'] = self.changed_cells()
            required = LEVEL.get('upgrade_count',1)
            upgrades = sum(
                self.layout.get(site) == (SAVED_LAYOUT[site][0] + '_fast', SAVED_LAYOUT[site][1])
                for site in LEVEL['upgrade_sites'])
            score['passed'] = score['passed'] and score['changed_cells'] == required and upgrades == required
        if self.commissioned is not None:
            cells = self.layout.keys() | self.commissioned.keys()
            changes = sum(self.layout.get(p) != self.commissioned.get(p) for p in cells)
            score.update(order=2, changed_cells=changes)
            score['passed'] = score['passed'] and changes <= LEVEL['retool_limit']
        return score, run

    def status(self):
        return dict(tick=self.tick,cost=self.cost,delivered=dict(Counter(p for _,p in self.deliveries)),
                    jammed=[list(p) for p in sorted(self.jams)],blueprint=self.blueprint())
