"""Replay the third trial up to its recovery notice and check the remaining actions."""
import json
import sys
from pathlib import Path
from game import LIMIT
from incident import IncidentShift
from dispatch.pilot import invoke, records, save


def check(folder):
    state=IncidentShift(json.loads((folder/"fixture.json").read_text("utf8")))
    for index,row in enumerate(records(folder),1):
        msg,_=invoke(state,row["request"])
        assert msg==row["result"]
        if "供应科 P3" in msg: break
    else: raise ValueError("Recovery notice not reached")
    tail=[dict(op="sample"),dict(op="hold",lane="RIGHT"),dict(op="next"),dict(op="next"),
          dict(op="sample"),dict(op="release",lane="RIGHT"),dict(op="submit")]
    assert index+len(tail)<=LIMIT
    samples={}
    for req in tail:
        if req["op"]=="sample":
            samples[state.elapsed]=dict(state.sample()["RIGHT"])
        msg,img=invoke(state,req)
        assert msg=="OK"
        if req["op"]=="sample":
            (folder/f"counterfactual-sample-{state.elapsed}.png").write_bytes(img)
    result=state.adjudicate()
    assert result["passed"]
    save(folder/"counterfactual.json",dict(model_prefix_actions=index,model_prefix_end=240,
         replacement_actions=tail,action_count=index+len(tail),right_samples=samples,score=result))
    print(f"{index} original actions + {len(tail)} replay actions: {result['good_at_destination']} good, {result['wrong']} wrong.")


if __name__=="__main__":
    check(Path(sys.argv[1]))
