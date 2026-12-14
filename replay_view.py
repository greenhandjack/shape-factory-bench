"""Build a local, offline viewer from the exact frames that were sent to the agent."""
import json,sys
from pathlib import Path

def write_view(folder):
    path=folder/'actions.jsonl'
    if not path.exists():return
    records=[json.loads(line) for line in path.read_text('utf8').splitlines() if line]
    if not records:return
    payload=json.dumps(records,ensure_ascii=True).replace('<','\\u003c')
    html="""<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>生产线盲测回放</title>
<style>body{max-width:860px;margin:20px auto;padding:0 12px;background:#101923;color:#eff5fa;font:16px system-ui,sans-serif}h1{font-size:24px}img{max-width:100%;display:block}nav{display:flex;gap:12px;align-items:center;margin:12px 0}button{background:#284455;color:white;border:0;border-radius:5px;padding:9px;cursor:pointer}input{flex:1}pre{white-space:pre-wrap;overflow-wrap:anywhere;color:#b7d6dd;background:#1d2c39;padding:12px}</style>
<h1>生产线盲测回放</h1><nav><button id=prev>上一帧</button><input id=bar aria-label="操作序号" type=range min=0 value=0><button id=next>下一帧</button><output id=count></output></nav><img id=im alt="Agent 实际收到的画面"><pre id=cmd></pre>
<script>const rec=PAYLOAD;const bar=document.querySelector('#bar');bar.max=rec.length-1;function show(i){bar.value=Math.max(0,Math.min(rec.length-1,i));const row=rec[Number(bar.value)];document.querySelector('#im').src=row.frame;document.querySelector('#count').textContent=(Number(bar.value)+1)+' / '+rec.length;document.querySelector('#cmd').textContent=JSON.stringify(row.request)+' · '+row.result}bar.oninput=()=>show(+bar.value);document.querySelector('#prev').onclick=()=>show(+bar.value-1);document.querySelector('#next').onclick=()=>show(+bar.value+1);show(0);</script></html>"""
    (folder/'replay.html').write_text(html.replace('PAYLOAD',payload),'utf8')
if __name__=='__main__':write_view(Path(sys.argv[1]))
