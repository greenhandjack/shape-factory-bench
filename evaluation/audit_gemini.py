"""Validate Gemini identity and raw usage, then apply the shared batch evidence audit."""
from collections import Counter
import argparse,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from text_gemini import TARGET,EXPECTED_MODEL,usage_counts
from text_session import rows,save
from text_batch import eligible,read
from text_audit import audit


def main(root):
    plan=read(root/'plan.json')
    assert plan['model']==TARGET and len(plan['tasks'])==50
    responses=0
    for task in plan['tasks']:
        folder=eligible(root,task)
        assert folder is not None,task
        config,result=read(folder/'config.json'),read(folder/'result.json')
        assert config['model']==result['model']==TARGET
        assert config['model_version']==EXPECTED_MODEL
        assert result['returned_models']==[EXPECTED_MODEL]
        assert config['settings']['reasoning_effort']=='high'
        assert not config['settings']['filesystem_tools'] and not config['settings']['web_tools']
        total=Counter()
        for event in rows(folder/'events.jsonl'):
            if event['kind']=='api_response':
                responses+=1
                assert event['model']==EXPECTED_MODEL
                raw=event['provider_usage']
                total.update(usage_counts(raw))
                assert not any(k in event for k in ['reasoning_content','thought_signature'])
        assert dict(total)==result['usage'],task
    save(root/'gemini-audit.json',dict(model=TARGET,returned_model=EXPECTED_MODEL,tasks=50,
        responses_verified=responses,raw_provider_usage_retained=True,
        output_includes_reasoning_without_double_counting=True))
    audit(root,'text_gemini.py')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path)
    main(p.parse_args().root.resolve())
