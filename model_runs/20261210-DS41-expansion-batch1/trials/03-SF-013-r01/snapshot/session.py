"""Image-only interaction protocol; internal layout and judge live on the host."""
import base64,json,sys
from engine import Factory,LEVEL
from render import frame

class Session:
    def __init__(self, layer_view=True):
        self.game=Factory.start_session();self.closed=False;self.actions=[]
        self.layer_view = layer_view

    def act(self,req):
        notice='OK';focus=None;report=None;sample=None
        if self.closed:notice='Session finished'
        else:
            try:
                if not isinstance(req,dict):raise ValueError()
                op=req.get('op')
                if not isinstance(op,str):raise ValueError()
                if op=='edit':self.game.edit(req['edits'])
                elif op=='step':self.game.advance(req['ticks'])
                elif op=='reset':self.game=Factory.start_session()
                elif op=='inspect':
                    x,y=req['x'],req['y']
                    if type(x)!=int or type(y)!=int or not(0<=x<LEVEL['width'] and 0<=y<LEVEL['height']):raise ValueError()
                    focus=x,y
                elif op=='test':report,sample=self.game.cold_test()
                elif op=='submit':
                    if 'saved_layout' in LEVEL and not (isinstance(req.get('diagnosis'),str) and req['diagnosis'].strip()):
                        notice='Submission requires a written diagnosis'
                    else:
                        if 'saved_layout' in LEVEL:
                            report,sample=self.game.cold_test()
                        self.closed=True
                elif op!='observe':raise ValueError()
            except (KeyError,TypeError,ValueError):
                notice='Action rejected; no change'
        self.actions.append({'request':req,'result':notice})
        img=frame(self.game,focus,report,sample,layer_view=self.layer_view)
        return {'message':notice,'mime':'image/png','image':base64.b64encode(img).decode('ascii')}

if __name__=='__main__':
    s=Session()
    for line in sys.stdin:
        try:req=json.loads(line)
        except ValueError:req=None
        print(json.dumps(s.act(req)),flush=True)
