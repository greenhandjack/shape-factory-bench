"""Launch a single local, human-playable instance of the same image-only interface."""
import argparse,json,os,threading,webbrowser
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import urlsplit
from task_catalog import ROOT,TASKS,LAYER_TASKS,REPAIR_TASKS,ORIGINAL,lesson_name,rules_for,task_id

class Handler(BaseHTTPRequestHandler):
    def send_body(self,status,mime,data):
        self.send_response(status);self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path=='/rules':
            return self.send_body(200,'text/plain; charset=utf-8',rules_for(self.server.lesson).encode())
        if self.path!='/':return self.send_error(404)
        html=(ROOT/'index.html').read_text('utf8')
        html=html.replace('图形工厂 · 工厂控制台', f'{task_id(self.server.lesson)} · 图形工厂')
        extra={}
        if self.server.lesson in LAYER_TASKS:
            for name,cn in [('cyan','青色'),('yellow','黄色'),('white','白色')]:
                extra[name]=cn+'涂装机';extra[name+'_fast']='快速'+cn+'涂装机'
        settings=dict(width=LEVEL['width'],height=LEVEL['height'],extra=extra,repair=self.server.lesson in REPAIR_TASKS)
        if 'upgrade_sites' in LEVEL:
            settings['sites']=LEVEL['upgrade_sites']
            settings['upgradeCount']=LEVEL.get('upgrade_count',1)
        html=html.replace('/*factory-settings*/{width:13,height:8,extra:{}}',json.dumps(settings))
        self.send_body(200,'text/html; charset=utf-8',html.encode())
    def do_POST(self):
        if self.path!='/action':return self.send_error(404)
        origin=self.headers.get('Origin')
        if origin and origin!=self.server.origin:return self.send_error(403)
        if self.headers.get_content_type()!='application/json':return self.send_error(415)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 1<=n<=16384:raise ValueError()
            req=json.loads(self.rfile.read(n))
        except ValueError:return self.send_error(400)
        # The human console can start a new game after submitting.
        if req=={'op':'new'}:self.server.game=Session();req={'op':'observe'}
        ans=self.server.game.act(req)
        self.send_body(200,'application/json',json.dumps(ans).encode())
    def log_message(self,*args):pass

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=0);parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--level',type=lesson_name,choices=TASKS,metavar='ID_OR_NAME',default=os.environ.get('FACTORY_LESSON') or ORIGINAL)
    args=parser.parse_args()
    os.environ['FACTORY_LESSON']='' if args.level==ORIGINAL else args.level
    from engine import LEVEL
    from session import Session
    with HTTPServer(('127.0.0.1',args.port),Handler) as server:
        server.game=Session();server.lesson=args.level;server.origin=f'http://127.0.0.1:{server.server_port}'
        print(server.origin,flush=True)
        if not args.no_browser:threading.Timer(.3,webbrowser.open,args=(server.origin,)).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass
