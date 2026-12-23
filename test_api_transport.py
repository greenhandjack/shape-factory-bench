"""No network calls: verify API deadline and usage accounting behavior."""
import time
import unittest
from text_deepseek import bounded_call,TurnDeadline,usage_counts


class TransportTests(unittest.TestCase):
    def test_completed_operation_returns_its_value(self):
        self.assertEqual(bounded_call(lambda:42,1),42)

    def test_deadline_interrupts_a_stalled_operation(self):
        start=time.monotonic()
        with self.assertRaises(TurnDeadline):
            bounded_call(lambda:time.sleep(1),.03)
        self.assertLess(time.monotonic()-start,.5)

    def test_operation_exception_is_not_hidden(self):
        def fail():raise ValueError('invalid response')
        with self.assertRaisesRegex(ValueError,'invalid response'):
            bounded_call(fail,1)

    def test_expired_budget_never_starts_a_request(self):
        calls=[]
        with self.assertRaises(TurnDeadline):
            bounded_call(lambda:calls.append(True),0)
        self.assertEqual(calls,[])

    def test_usage_subtotals_are_not_added_to_totals_twice(self):
        self.assertEqual(usage_counts(dict(prompt_tokens=100,completion_tokens=20,total_tokens=120,
            prompt_tokens_details=dict(cached_tokens=80),completion_tokens_details=dict(reasoning_tokens=15))),
            dict(inputTokens=100,outputTokens=20,totalTokens=120,cachedInputTokens=80,reasoningOutputTokens=15))
