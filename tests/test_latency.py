import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import ledger  # noqa: E402
import llm  # noqa: E402
import router  # noqa: E402


class Timing(unittest.TestCase):
    def test_streamed_call_has_ttft_and_speed(self):
        llm.take_usage()
        llm._call_begin()
        time.sleep(0.02)
        llm.mark_first()
        time.sleep(0.02)
        llm.mark_first(True)
        llm.note_usage({"output_tokens": 40})
        time.sleep(0.03)
        llm._call_end(True)
        u = llm.take_usage()
        self.assertGreaterEqual(u["ttft_ms"], 15)
        self.assertGreater(u["first_text_ms"], u["ttft_ms"])
        self.assertEqual(u["gen_out"], 40)
        self.assertGreater(u["gen_ms"], 0)

    def test_non_streaming_is_no_data_not_zero(self):
        llm.take_usage()
        llm._call_begin()
        llm.note_usage({"output_tokens": 40})
        llm._call_end(True)
        u = llm.take_usage()
        self.assertIsNone(u["ttft_ms"])
        self.assertEqual(u["gen_ms"], 0)

    def test_ledger_percentiles_skip_no_data(self):
        d = tempfile.mkdtemp()
        led = ledger.Ledger(os.path.join(d, "e.db"), "9.9")
        mon = router.Monitor(on_done=led.record)
        for tt, stream in ((300, True), (900, True), (None, False)):
            r = mon.start("hola") if hasattr(mon, "start") else None
            r.begin("llm")
            r.add_usage("llm", {"in": 10, "out": 50, "cached": 0, "ttft_ms": tt, "first_text_ms": tt and tt + 100, "gen_ms": 1000 if stream else 0, "gen_out": 50})
            r.end("llm", "hit", note="Claude")
            r.finish()
        row = led.latency()[0]
        self.assertEqual((row["requests"], row["no_data"]), (3, 1))
        self.assertEqual(row["ttft_p95"], 900)
        self.assertEqual(row["tok_s_p50"], 50.0)


class Goodput(unittest.TestCase):
    def _led(self):
        led = ledger.Ledger(os.path.join(tempfile.mkdtemp(), "e.db"), "9.9")
        return led

    def _add(self, led, total, ttft, status="hit", cancelled=False):
        mon = router.Monitor(on_done=led.record)
        r = mon.start("x")
        r.begin("llm")
        r.add_usage("llm", {"in": 1, "out": 1, "cached": 0, "ttft_ms": ttft, "gen_ms": 100 if ttft else 0, "gen_out": 5})
        if cancelled:
            r.detail("llm", cancelled=True)
        r.end("llm", status, note="Claude", ms=total)
        r.t0 -= total / 1000.0
        r.finish()

    def test_on_time_needs_both_targets_and_cancel_is_late(self):
        led = self._led()
        a, b = ledger.SLO_START_MS, ledger.SLO_FINISH_MS
        self._add(led, b - 1000, a - 100)             # a tiempo
        self._add(led, b - 1000, a + 1000)            # inicio tarde
        self._add(led, b + 5000, a - 100)             # final tarde
        self._add(led, 1000, a - 100, cancelled=True)  # cancelada
        self._add(led, b - 1000, None)                # sin streaming: solo cuenta el final
        g = led.goodput()
        self.assertEqual((g["requests"], g["on_time"]), (5, 2))
        self.assertEqual(g["providers"][0]["cancelled"], 1)
        self.assertEqual(g["providers"][0]["no_ttft"], 1)
        self.assertTrue(g["provisional"])


if __name__ == "__main__":
    unittest.main()
