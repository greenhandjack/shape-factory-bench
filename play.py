"""Launch a single local, human-playable instance of the same image-only interface."""
import argparse,json,os,threading,webbrowser
from http.server import BaseHTTPRequestHandler,HTTPServer
from html import escape
from evaluation.suite import BY_ID, FAMILIES, NAMES, select
from task_catalog import ROOT,TASKS,LAYER_TASKS,REPAIR_TASKS,ORIGINAL,lesson_name,rules_for,task_id


DISPATCH = 'shift-dispatch-v4-rebook'


def menu_choice(text):
    text = text.strip()
    if text.upper() == 'V4' or text.lower() == DISPATCH or text == BY_ID[DISPATCH]['name']:
        return DISPATCH
    for task, name in NAMES.items():
        row = BY_ID[task]
        if (text.upper() in (row["key"], task, task[3:], str(int(task[3:])))
                or text.lower() == name.lower() or text == row["name"]):
            return name
    raise ValueError("没有这个题号，请按菜单选择。")


def menu():
    print("FactoryReason · 输入快捷键、题号或题名，按回车启动")
    for role, label in [("calibration", "基础校准"), ("main", "主测"), ("diagnostic", "专项诊断 · 不计入默认测评")]:
        rows = [r for r in select(role) if r["id"] in NAMES]
        print(f"\n{label}（{len(rows)} 题）")
        for row in rows:
            print(f"  [{row['key']}] {row['id']}  {row['difficulty']}  {FAMILIES[row['family']]}  {row['name']}")
    print(f"\n独立调度候选\n  [V4] {BY_ID[DISPATCH]['name']}")
    while True:
        try:
            text = input("\n选题（例如 A、14、SF-014；回车退出）：")
            if not text.strip():
                raise SystemExit(0)
            return menu_choice(text)
        except ValueError as error:
            print(error)
        except EOFError:
            raise SystemExit(0)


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
        row = BY_ID[task_id(self.server.lesson)]
        title = f"FactoryReason · {row['id']} {row['name']} · {row['difficulty']}"
        html = html.replace('图形工厂 · 工厂控制台', escape(title))
        extra={}
        if self.server.lesson in LAYER_TASKS:
            for name,cn in [('cyan','青色'),('yellow','黄色'),('white','白色')]:
                extra[name]=cn+'涂装机';extra[name+'_fast']='快速'+cn+'涂装机'
        settings=dict(width=LEVEL['width'],height=LEVEL['height'],extra=extra,repair=self.server.lesson in REPAIR_TASKS,staged='next_target' in LEVEL)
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
        # Only the human console receives a final summary. Agent responses stay image-only.
        session = self.server.game
        if 'next_target' in LEVEL:
            ans['commissioned'] = session.game.commissioned is not None
        if session.closed:
            ans['final'] = session.final_score()
        elif session.exhausted:
            ans['exhausted'] = True
        self.send_body(200,'application/json',json.dumps(ans).encode())
    def log_message(self,*args):pass

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=0);parser.add_argument('--no-browser',action='store_true')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--menu', action='store_true', help='Choose from the evaluation catalog')
    selection.add_argument('--level',type=lesson_name,choices=[*TASKS,DISPATCH],metavar='ID_OR_NAME',default=os.environ.get('FACTORY_LESSON') or ORIGINAL)
    args=parser.parse_args()
    if args.menu:
        args.level = menu()
    if args.level == DISPATCH:
        from candidate_v4.console import serve
        serve(args.port,not args.no_browser)
        raise SystemExit(0)
    os.environ['FACTORY_LESSON']='' if args.level==ORIGINAL else args.level
    from engine import LEVEL
    from session import Session
    with HTTPServer(('127.0.0.1',args.port),Handler) as server:
        server.game=Session();server.lesson=args.level;server.origin=f'http://127.0.0.1:{server.server_port}'
        print(server.origin,flush=True)
        if not args.no_browser:threading.Timer(.3,webbrowser.open,args=(server.origin,)).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass
