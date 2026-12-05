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


if __name__ == "__main__":
    unittest.main()
