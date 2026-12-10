"""Private Pi endpoint; only the generic receipt and PNG go to the model."""
import json,sys
from pathlib import Path
from engine import LESSON
from run_store import RunStore

def main():
    for stream in (sys.stdin,sys.stdout):
        if hasattr(stream,'reconfigure'):
            stream.reconfigure(encoding='utf-8',errors='strict')
    with RunStore(Path(sys.argv[1]), LESSON) as run:
        try:req=json.load(sys.stdin)
        except ValueError:req=None
        print(json.dumps(run.act(req)),flush=True)
if __name__=='__main__':main()
