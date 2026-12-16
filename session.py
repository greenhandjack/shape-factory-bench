"""Image-only interaction protocol; internal layout and judge live on the host."""
import base64,json,sys
from engine import Factory,LEVEL
from render import frame

class Session:
    def __init__(self, layer_view=True):
        self.game=Factory.start_session();self.closed=False;self.actions=[]
        self.layer_view = layer_view
        self.action_limit = LEVEL.get('max_actions')
        self.submission_score = None

    @classmethod
    def restore(cls, records):
        return cls.audit(records)

    @property
    def exhausted(self):
        return self.action_limit is not None and len(self.actions) >= self.action_limit

    def final_score(self):
        if not self.closed:
            return None
        return self.submission_score if self.submission_score is not None else self.game.score()

    @classmethod
    def audit(cls, records):
        """Replay requests, not claimed receipts. Limits come from the level, never the log."""
        session = cls()
        session.first_layout = None
        for index, record in enumerate(records, 1):
            if session.exhausted or session.closed:
                raise ValueError(f'Action {index} after session lock')
            if record.get('action_limit', session.action_limit) != session.action_limit:
                raise ValueError(f'Wrong action limit at action {index}')
            reply = session.act(record['request'], render_image=False)
            if reply['message'] != record['result']:
                raise ValueError(f'Receipt differs at action {index}')
            if session.first_layout is None and session.game.layout:
                session.first_layout = session.game.blueprint()
        return session

    def act(self,req, *, render_image=True):
        notice='OK';focus=None;report=None;sample=None
        if self.exhausted or self.closed:
            img=frame(self.game,layer_view=self.layer_view)
            return {'message':'Session finished' if self.closed else 'Game action limit reached; session locked','mime':'image/png','image':base64.b64encode(img).decode('ascii')}
        try:
            if not isinstance(req,dict):raise ValueError()
            op=req.get('op')
            if op=='edit' and 'upgrade_sites' in LEVEL:
                notice='Use submit to authorize the retrofit' if 'upgrade_count' in LEVEL else 'Use submit to authorize one upgrade'
            elif op=='edit':self.game.edit(req['edits'])
            elif op=='step':self.game.advance(req['ticks'])
            elif op=='reset':self.game=Factory.start_session()
            elif op=='commission':self.game.commission()
            elif op=='inspect':
                x,y=req['x'],req['y']
                if type(x)!=int or type(y)!=int or not(0<=x<LEVEL['width'] and 0<=y<LEVEL['height']):raise ValueError()
                focus=x,y
            elif op=='test':report,sample=self.game.cold_test()
            elif op=='submit':
                if 'next_target' in LEVEL and self.game.commissioned is None:
                    notice='Commission the first order before submitting'
                elif 'saved_layout' in LEVEL and not (isinstance(req.get('diagnosis'),str) and req['diagnosis'].strip()):
                    notice='Submission requires a written diagnosis'
                elif 'upgrade_sites' in LEVEL:
                    forecast = req.get('forecast')
                    size = 2*(LEVEL['upgrade_count']+1) if 'upgrade_count' in LEVEL else len(LEVEL['upgrade_sites'])
                    if not isinstance(forecast,list) or len(forecast)!=size or any(
                            type(n)!=int or n<0 for n in forecast):
                        notice='Supply six nonnegative integer counts' if 'upgrade_count' in LEVEL else 'Supply integer forecasts for A, B and C'
                    else:
                        self.game.apply_submission_upgrade(req)
                        self.submission_score = self.game.upgrade_assessment(forecast)
                        report,sample=self.game.cold_test()
                        report.update(self.submission_score)
                        self.closed=True
                else:
                    if 'saved_layout' in LEVEL:
                        report,sample=self.game.cold_test()
                    self.closed=True
            elif op!='observe':raise ValueError()
        except (KeyError,TypeError,ValueError):
            notice='Action rejected; no change'
        self.actions.append({'request':req,'result':notice})
        if self.action_limit is not None:
            self.actions[-1]['action_limit'] = self.action_limit
        if not render_image:
            return {'message':notice}
        img=frame(self.game,focus,report,sample,layer_view=self.layer_view)
        response = {'message':notice,'mime':'image/png','image':base64.b64encode(img).decode('ascii')}
        if self.action_limit is not None:
            remaining = self.action_limit - len(self.actions)
            feedback = f'{notice} | 剩余操作 {remaining}/{self.action_limit}'
            if not remaining and not self.closed:
                feedback += '，本次未提交，产线已锁定'
            response['feedback'] = feedback
        return response

if __name__=='__main__':
    s=Session()
    for line in sys.stdin:
        try:req=json.loads(line)
        except ValueError:req=None
        print(json.dumps(s.act(req)),flush=True)
