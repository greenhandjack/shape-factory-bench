"""Offline checks for Gemini protocol controls and signed tool continuation."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import text_gemini


class GeminiAdapterTests(unittest.TestCase):
    def test_usage_adds_separate_reasoning_once(self):
        counts=text_gemini.usage_counts(dict(prompt_tokens=1253,completion_tokens=28,total_tokens=1403,
            completion_tokens_details=dict(reasoning_tokens=122)))
        self.assertEqual((counts['outputTokens'],counts['reasoningOutputTokens'],counts['totalTokens']),(150,122,1403))
        self.assertEqual(counts['providerCompletionTokens'],28)

    def test_usage_does_not_double_count_inclusive_reasoning(self):
        counts=text_gemini.usage_counts(dict(prompt_tokens=100,completion_tokens=30,total_tokens=130,
            completion_tokens_details=dict(reasoning_tokens=20)))
        self.assertEqual((counts['outputTokens'],counts['reasoningOutputTokens'],counts['totalTokens']),(30,20,130))

    def test_request_uses_gemini_high_and_checks_actual_model(self):
        class Reply:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self):return json.dumps(dict(model=text_gemini.EXPECTED_MODEL,choices=[])).encode()
        seen={}
        def open_request(request,timeout):
            seen.update(json.loads(request.data))
            return Reply()
        with patch.object(text_gemini,"credentials",return_value=("https://example.invalid/v1","fixture-key")), \
             patch.object(text_gemini.urllib.request,"urlopen",side_effect=open_request):
            client=text_gemini.Client()
            result=client.complete([dict(role="user",content="fixture")],None,5)
        self.assertEqual(result["model"],"google/gemini-4-argon")
        self.assertEqual(seen["model"],"gemini-4-argon")
        self.assertEqual(seen["reasoning_effort"],"high")
        self.assertNotIn("thinking",seen)
        self.assertNotIn("max_tokens",seen)

    def test_signed_continuation_stays_in_ram_and_records_replay(self):
        script=r'''
import json
from pathlib import Path
import tempfile
import text_gemini as adapter
hidden="provider-signature-and-reasoning-must-not-persist"
class FakeClient:
    def __init__(self):self.n=0
    def complete(self,messages,tool,seconds):
        self.n+=1
        if self.n>1:
            signed=next(m for m in messages if m.get("role")=="assistant" and m.get("tool_calls"))
            assert signed["extra_content"]["google"]["thought_signature"]==hidden
            assert any(isinstance(m.get("content"),list) and any(p.get("type")=="image_url" for p in m["content"]) for m in messages)
        if self.n==1:
            message=dict(role="assistant",content=None,reasoning_content=hidden,
                extra_content=dict(google=dict(thought_signature=hidden)),
                tool_calls=[dict(id="observe-1",type="function",function=dict(name="factory",arguments='{"op":"observe"}'))])
        elif self.n==2:
            message=dict(role="assistant",content=None,tool_calls=[
                dict(id="submit-2",type="function",function=dict(name="factory",arguments='{"op":"submit"}'))])
        else:
            assert tool is None
            message=dict(role="assistant",content="Fixture complete.")
        return dict(model=adapter.EXPECTED_MODEL,choices=[dict(message=message,finish_reason="tool_calls" if self.n<3 else "stop")],
            usage=dict(prompt_tokens=4,completion_tokens=2,total_tokens=6))
adapter.Client=FakeClient
with tempfile.TemporaryDirectory() as temporary:
    root=Path(temporary)/"attempt"
    assert adapter.run("SF-001",root,1)==0
    result=json.loads((root/"result.json").read_text("utf8"))
    assert result["submitted"] and result["replay_ok"] and result["verified_frames"]==2
    assert result["returned_models"]==["google/gemini-4-argon"]
    assert result["usage"]["totalTokens"]==18
    assert result["score"]["passed"] is False
    assert all(hidden not in p.read_text("utf8") for p in root.iterdir() if p.is_file())
'''
        completed=subprocess.run([sys.executable,"-B","-c",script],cwd=Path(__file__).resolve().parent,
                                 capture_output=True,text=True,encoding="utf8",timeout=60)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)


if __name__=="__main__":unittest.main()
