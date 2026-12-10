"""Private authoring specification for SF-014..020. Never sent to model subjects."""
import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Layout:
    def __init__(self):
        self.cells = {}
    def put(self,x,y,kind='belt',direction='S'):
        if (x,y) in self.cells:
            raise ValueError('Reference cell overlap: '+str((x,y)))
        self.cells[x,y] = (kind,direction)
    def line(self,points):
        for x,y,d in points: self.put(x,y,'belt',d)
    def rows(self):
        return [[x,y,k,d] for (x,y),(k,d) in sorted(self.cells.items())]


def cost(rows):
    price={'belt':1,'turn':2,'cut':3,'fuse':5,'stack':6}
    return sum(price.get(k,10 if k.endswith('_fast') else 4) for x,y,k,d in rows)


def changed(rows, edits):
    cells={(x,y):(k,d) for x,y,k,d in rows}
    for x,y,k,d in edits: cells[x,y]=(k,d)
    return [[x,y,k,d] for (x,y),(k,d) in sorted(cells.items())]


def four_layers():
    b=Layout(); sources=[]
    materials=[('C','cyan','R','yellow'),('S','red','C','white'),
               ('R','blue','S','yellow'),('C','white','R','cyan')]
    for x,(a,ink_a,z,ink_b) in zip((1,5,9,13),materials):
        sources += [[x,0,'S',a+'u--'+a+'u--'],[x+2,2,'S',z+'u--'+z+'u--']]
        b.put(x,1,ink_a+'_fast'); b.put(x,2,'turn');b.put(x,3,'fuse')
        b.put(x+2,3,ink_b+'_fast','W');b.put(x+1,3,'belt','W')
    for x in (1,9):
        b.line([(x,y,'S') for y in range(4,7)]+[(x,7,'E')]+[(x+i,7,'E') for i in range(1,4)])
    for x in (5,13):
        b.line([(x,y,'S') for y in range(4,7)])
        b.put(x,7,'stack','E')
    b.line([(6,7,'E'),(7,7,'S'),(7,8,'S'),(7,9,'S'),(7,10,'S'),
            (7,11,'E'),(8,11,'E'),(9,11,'E'),(10,11,'E'),
            (14,7,'S'),(14,8,'S'),(14,9,'S'),(14,10,'W'),(13,10,'W'),(12,10,'W'),(11,10,'S')])
    b.put(11,11,'stack','E');b.line([(x,11,'E') for x in range(12,16)])
    return b.rows(),sources,'RyCcRyCc:CwSrCwSr:SyRbSyRb:RcCwRcCw',[16,11],18,13


def common_transform():
    b=Layout()
    sources=[[1,2,'E','RuCuSuRu'],[5,0,'S','CuSuRuCu'],[9,0,'S','SuRuCuSu']]
    b.line([(2,2,'E'),(3,2,'E'),(4,2,'E'),(5,1,'S'),(6,2,'E'),(7,2,'E'),(8,2,'E'),(9,1,'S')])
    b.put(5,2,'stack','E');b.put(9,2,'stack','E')
    for x,y,k,d in [(10,2,'turn','S'),(10,3,'cut','S'),(10,4,'turn','S'),
                     (10,5,'turn','E'),(11,5,'turn','E'),(12,5,'blue_fast','S')]: b.put(x,y,k,d)
    b.line([(12,6,'S'),(12,7,'E'),(13,7,'E')])
    return b.rows(),sources,'----SbRb:----RbCb:----CbSb',[14,7],16,10


def diagonal_quarters():
    b=Layout();sources=[]
    for x,material,ink,rotations in [(1,'C','cyan',0),(5,'R','yellow',2),(9,'S','red',1),(13,'C','white',3)]:
        sources.append([x,0,'S',(material+'u')*4])
        for y,k in [(1,'cut'),(2,'turn'),(3,'cut'),(4,ink+'_fast')]: b.put(x,y,k)
        for n in range(rotations): b.put(x,5+n,'turn')
    b.line([(1,5,'S'),(1,6,'S'),(1,7,'S'),(1,8,'E'),(2,8,'E'),(3,8,'E'),(4,8,'S'),(4,9,'E'),
            (5,7,'S'),(5,8,'S'),(6,9,'E'),(7,9,'S'),(7,10,'S'),(7,11,'E'),(8,11,'E'),(9,11,'E'),(10,11,'E'),
            (9,6,'S'),(9,7,'S'),(9,8,'S'),(9,9,'E'),(10,9,'E'),(11,9,'E'),(12,9,'E'),(13,8,'S'),
            (14,9,'S'),(14,10,'W'),(13,10,'W'),(12,10,'W'),(11,10,'S')])
    b.put(5,9,'fuse','E');b.put(13,9,'fuse','E');b.put(11,11,'stack','E')
    b.line([(x,11,'E') for x in range(12,16)])
    return b.rows(),sources,'Cc--Ry--:--Sr--Cw',[16,11],18,13


def narrow_gates():
    b=Layout();sources=[]
    for y,a,ink_a,z,ink_b in [(0,'C','cyan','R','yellow'),(6,'S','white','C','red')]:
        sources += [[1,y,'S',(a+'u')*4],[5,y,'S',(z+'u')*4]]
        b.put(1,y+1,'cut');b.put(1,y+2,ink_a+'_fast')
        b.line([(1,y+3,'S'),(1,y+4,'S'),(1,y+5,'E'),(2,y+5,'E'),(3,y+5,'E'),(4,y+5,'E')])
        for dy,k in [(1,'cut'),(2,'turn'),(3,'turn'),(4,ink_b+'_fast')]: b.put(5,y+dy,k)
        b.put(5,y+5,'fuse','E')
    b.line([(x,5,'E') for x in range(6,14)]+[(14,5,'S')]+[(14,y,'S') for y in range(6,11)])
    b.line([(x,11,'E') for x in range(6,14)])
    b.put(14,11,'stack','E');b.put(15,11,'belt','E')
    return b.rows(),sources,'SwCrCrSw:CcRyRyCc',[16,11],18,14


def dual_handover():
    b=Layout();sources=[]
    for x in (0,10):
        for dx,shape,ink in [(0,'CuRuSuCu','cyan'),(2,'SuCuRuSu','white'),(4,'RuSuCuRu','yellow')]:
            sources.append([x+dx,0,'S',shape]);b.put(x+dx,1,ink+'_fast')
        b.line([(x,2,'S'),(x,3,'E'),(x+1,3,'E'),(x+2,2,'S'),(x+3,3,'E'),(x+4,2,'S')])
        b.put(x+2,3,'stack','E');b.put(x+4,3,'stack','E')
        for dx,y,k,d in [(5,3,'turn','S'),(5,4,'cut','S'),(5,5,'turn','E'),(6,5,'turn','E'),(7,5,'turn','S')]: b.put(x+dx,y,k,d)
        b.line([(x+7,6,'S'),(x+7,7,'S')])
    b.line([(7,8,'E'),(8,8,'S'),(8,9,'E'),(17,8,'W')]+[(x,8,'W') for x in range(16,10,-1)]+[(10,8,'S'),(10,9,'W')])
    return b.rows(),sources,'----ScCc:----RwSw:----CyRy',[9,9],19,11


def masked_jam():
    rows,sources,target,hub,w,h=diagonal_quarters()
    rows=changed(rows,[[15,11,'stack','E']])
    rows += [[16,7,'white_fast','S'],[16,8,'turn','S'],[16,9,'belt','S'],[16,10,'belt','W'],[15,10,'belt','S']]
    sources += [[16,6,'S','RbCbRbCb']]
    return rows,sources,target+':CwRwCwRw',hub,w,h


def rotated_four():
    rows,sources,target,hub,w,h=four_layers()
    rows=changed(rows,[[12,11,'turn','E']])
    layers=[]
    for layer in target.split(':'):
        q=[layer[i:i+2] for i in range(0,8,2)];layers.append(''.join(q[-1:]+q[:-1]))
    return rows,sources,':'.join(layers),hub,w,h


SPECS=[
    (14,'crossed-four-storey','四层交错订单',four_layers,'construction',[],
     [[1,1,'cyan','S']],[[3,3,'red_fast','W']],[[5,7,'stack','S']]),
    (15,'coaxial-three-storey','共轴三层订单',common_transform,'construction',[],
     [[12,5,'blue','S']],[[10,2,'belt','S']],[[5,2,'stack','N']]),
    (16,'diagonal-lattice','双色稀疏叠片',diagonal_quarters,'construction',[],
     [[1,4,'cyan','S']],[[1,3,'belt','S']],[[5,5,'belt','S'],[5,6,'belt','S']]),
    (17,'two-gate-assembly','双闸道装配',narrow_gates,'construction',[],
     [[1,2,'cyan','S']],[[14,10,'turn','S']],[[8,5,'belt','W']]),
    (18,'handover-after-trimming','裁切线交接',dual_handover,'repair',
     [[0,1,'cyan','S'],[13,3,'turn','E'],[14,1,'white_fast','S']],None,None,None),
    (19,'masked-assembly-jam','停线后的第二个故障',masked_jam,'repair',
     [[5,5,'belt','S'],[5,6,'belt','S'],[16,7,'blue_fast','S'],[16,8,'belt','S']],None,None,None),
    (20,'four-storey-rate-audit','四层产线验收',rotated_four,'repair',
     [[1,1,'cyan','S'],[9,1,'blue','S'],[7,3,'red_fast','W'],[15,3,'yellow_fast','W'],[12,11,'belt','E']],None,None,None),
]


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')


def repair_expected(number,mask):
    if number==18:
        left=30 if mask&1 else 10
        right_ok=(mask&6)==6
        return dict(passed=mask==7,correct=[left+(30 if right_ok else 0)]*3,wrong=[0 if right_ok else 30]*3)
    if number==19:
        good=mask==15
        blocked=(mask&3)==0
        return dict(passed=good,correct=[30 if good else 0]*3,wrong=[0 if good or blocked else 30]*3)
    rate=30 if (mask&3)==3 else 10
    quality=(mask&28)==28
    return dict(passed=mask==31,correct=[rate if quality else 0]*3,wrong=[0 if quality else rate]*3)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write',action='store_true');args=parser.parse_args()
    if not args.write: parser.error('Use --write once to create unpublished task definitions')
    catalog_path=ROOT/'tasks/catalog.json';ids_path=ROOT/'task_ids.json'
    catalog=json.loads(catalog_path.read_text('utf8'));ids=json.loads(ids_path.read_text('utf8'))
    # Never overwrite existing tasks or finalized trial artifacts.
    for number,name,*rest in SPECS:
        if name in catalog or f'SF-{number:03}' in ids or (ROOT/'tasks'/name).exists():
            raise ValueError('Task already exists; inspect rather than overwrite: '+name)
    for number,name,title,build,mode,faults,slow,geometry,ports in SPECS:
        rows,sources,target,hub,width,height=build()
        occupied={(x,y) for x,y,k,d in rows}|{tuple(s[:2]) for s in sources}|{tuple(hub)}
        assert len(rows)==len({tuple(r[:2]) for r in rows})
        rocks=([[8,y] for y in range(height) if y not in (5,11)] if number==17 else
               [[x,y] for x,y in [(0,5),(3,5),(8,6),(12,4),(16,2),(4,10)] if x<width and y<height and (x,y) not in occupied])
        assert not occupied.intersection(map(tuple,rocks))
        budget=cost(rows)+(3 if number==15 else 8)
        level=dict(width=width,height=height,budget=budget,warmup=40,window=60,windows=3,
                   minimum=50 if number==18 else 25,sources=sources,target=target,hub=hub,rocks=rocks)
        expected=dict(passed=True,correct=[60 if number==18 else 30]*3,wrong=[0]*3,cost=cost(rows))
        checks=dict(references={'standard':dict(blueprint=rows,expected=expected)},negatives={})
        if mode=='repair':
            level.update(saved_layout=changed(rows,faults),save_tick=221,max_changed_cells=len(faults))
            # Every proper subset is a legal counterfactual, including masked faults.
            for mask in range((1<<len(faults))-1):
                remaining=[fault for i,fault in enumerate(faults) if not mask&(1<<i)]
                checks['negatives'][f'fix_subset_{mask:02}']=dict(reference='standard',edits=remaining,expected=repair_expected(number,mask))
            checks['initial_expected']=repair_expected(number,0)
            text=(f'# SF-{number:03} {title}\n\n你接手了画面中的运行存档。请查明整批订单不通过的原因，修复产线并提交简短维修说明。'
                  '订单的形状、颜色、层序与朝向以本轮图片为准。\n\n'
                  f'预算 {budget}，最终布局与存档最多相差{len(faults)}格；增加、拆除、换型、换方向均按坐标计数。'
                  '调试期间可临时改动，恢复原状不占最终名额。'
                  f'预热 40 拍后，连续三个60拍窗口，每窗至少{level["minimum"]}件正确品且零错品。'
                  '维修说明须引用实际观察或试车，解释故障与结果的关系；随布局用diagnosis字段提交。\n')
        else:
            checks['negatives']={
                'quality_correct_rate_too_low':dict(reference='standard',edits=slow,expected=dict(passed=False,correct=[10]*3,wrong=[0]*3)),
                'geometry_or_color_mismatch':dict(reference='standard',edits=geometry,expected=dict(passed=False,correct=[0]*3,wrong=[30]*3)),
                'assembly_or_port_blockage':dict(reference='standard',edits=ports,expected=dict(passed=False,correct=[0]*3,wrong=[0]*3))}
            text=(f'# SF-{number:03} {title}\n\n根据本轮画面中的来料、订单与障碍，从空地图建立持续生产的流水线。'
                  '订单从L1底层向上排列，所有图标采用相同屏幕朝向。请自行规划加工、布线和装配方案。\n\n'
                  f'预算 {budget}。预热 40 拍，连续三个60拍窗口，每窗至少25件正确品且零错品。'
                  '允许不同的有效布局；完成后提交最终产线。\n')
        folder=ROOT/'tasks'/name;folder.mkdir()
        write_json(folder/'level.json',level);write_json(folder/'validation.json',checks);(folder/'task.md').write_text(text,'utf8')
        catalog[name]=dict(title=title,category='coupled-repair' if mode=='repair' else 'coupled-assembly',mode=mode,
                           difficulty='challenge-candidate-unmeasured',provenance='Project-authored order, circuit and constraints; inherited factory mechanics.',
                           batch='challenge-batch2')
        ids[f'SF-{number:03}']=name
        print(f'SF-{number:03} {name}: {len(sources)} feeds, {len(target.split(":"))} layers, {len(rows)} devices, reference cost {cost(rows)}, {len(checks["negatives"])} counterfactuals')
    write_json(catalog_path,catalog);write_json(ids_path,ids)


if __name__=='__main__': main()
