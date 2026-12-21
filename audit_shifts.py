"""Independent physical checks for the two recorded shifts. Run from the suite root."""
import subprocess
import sys
from pathlib import Path
from text_batch import eligible,read,CANDIDATES
from text_session import rows,save,game_for,verify


def check(task,folder):
    load=game_for(task)
    cfg=read(folder/'fixture.json')
    result=read(folder/'result.json')
    actions=rows(folder/'actions.jsonl')
    assert cfg==load.level
    if task=='shift-dispatch-v3':
        from dispatch.audit import split_check
        assert verify(task,folder)==len(actions)
        output=split_check(folder,cfg,result,[dict(r,tick=r['host']['tick']) for r in actions])
    else:
        from continuity.audit import audit
        output=audit(folder,cfg,result,actions)
    save(folder/'independent-audit.json',output)
    print(task,output)


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    if len(sys.argv)==3:
        check(sys.argv[2],eligible(root,sys.argv[2]))
    else:
        for task in CANDIDATES:
            subprocess.run([sys.executable,'-B','-X','utf8',__file__,str(root),task],check=True)
