"""Dispatch bridge for the two supported editions. No screenshot files or HTML."""
from copy import deepcopy
from importlib import import_module
import json
from pathlib import Path
import sys

from text_session import ROOT


class ShiftGame:
    def __init__(self, task):
        self.lesson=task
        self.modern=task=='shift-dispatch-v4-rebook'
        if task not in ('shift-dispatch-v3','shift-dispatch-v4-rebook'):
            raise KeyError(task)
        package='candidate_v4' if self.modern else 'dispatch'
        directory=ROOT/package
        sys.path.insert(0,str(directory))
        self.driver=import_module(package+'.pilot')
        if Path(self.driver.HERE)!=directory:
            raise RuntimeError('Use one process per task')
        edition=task.removeprefix('shift-dispatch-')
        self.level=json.loads((directory/(edition+'.json')).read_text('utf8'))
        self.rules=(directory/(edition+'-order.md')).read_text('utf8')
        self.cap=self.native=self.level.get('limit',self.driver.LIMIT)
        self.tool=json.loads((ROOT/'evaluation'/(edition+'-tool.json')).read_text('utf8'))
        deps=['game','display','lanes','incident','pilot']
        if self.modern:
            deps+=['fleet','fleet_display','fleet_score','continuity/shift','continuity/rebook',
                   'continuity/panel','continuity/rebook_panel','continuity/rebook_score','continuity/solver']
            from continuity.rebook import Rebooking
            cls=Rebooking
        else:
            cls=self.driver.IncidentShift
        self.extra_files=['text_dispatch.py',*[package+'/'+n+'.py' for n in deps]]
        self.g=cls(deepcopy(self.level))
        self.calls=0

    @property
    def closed(self):
        return self.g.closed

    def act(self,req, *, render_image=True):
        g=self.g
        self.calls+=1
        if render_image:
            msg,img=self.driver.invoke(g,req)
        else:
            try:
                msg=g.act(req)
            except ValueError as error:
                msg=str(error)
            img=None
        left=self.cap-self.calls
        receipt=msg+f" | 剩余 {left} 次"+(" | 已结班" if g.closed else "")
        state=dict(tick=g.elapsed,notices=len(g.notices))
        if self.modern:
            state.update(phase=g.phase,slot=g.slot,stage='rebook' if g.filed else 'schedule',
                         delivered=g.current.credited,installed=g.current.plan)
        else:
            state.update(shipped=len(g.receipts),gates=deepcopy(g.gates),installed=g.plan)
        row=dict(request=req,result=msg,rejected=msg.splitlines()[0]!='OK',feedback=receipt,
                 remaining=left,closed=g.closed,host=state)
        return row,img

    def finish(self):
        g=self.g
        files={'fixture.json':self.level,'notices.json':g.notices}
        if self.modern:
            files.update({'fleet.json':g.ledger(),'shipments.json':g.shipments()})
        else:
            files['shipments.json']=g.receipts
        return g.adjudicate(),files
