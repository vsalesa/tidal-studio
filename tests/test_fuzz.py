"""Property-based tests (Hypothesis): the parsers must survive arbitrary input and never truncate a song."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
try:
    from hypothesis import given, settings, strategies as st
except ImportError:  # optional dev dependency (installed in CI)
    raise unittest.SkipTest("hypothesis not installed")

import assistant, score, songimport  # noqa: E402

FAST = settings(max_examples=150, deadline=None)


class FuzzMaestroReply(unittest.TestCase):
    @FAST
    @given(st.text())
    def test_parse_reply_never_crashes(self, raw):
        r = assistant.parse_reply(raw)
        self.assertIsInstance(r, dict)
        self.assertIn("mensaje", r)

    @FAST
    @given(st.text())
    def test_check_reply_never_crashes(self, raw):
        errs, _ = assistant.check_reply(raw)
        self.assertIsInstance(errs, list)

    @FAST
    @given(st.dictionaries(st.text(max_size=8), st.one_of(st.text(max_size=20), st.integers(), st.none(),
                                                           st.lists(st.text(max_size=5), max_size=4)), max_size=6))
    def test_json_object_without_message_never_leaks_raw_json(self, d):
        import json
        d.pop("mensaje", None)
        r = assistant.parse_reply(json.dumps(d))
        self.assertNotIn('{"', str(r.get("mensaje", "")))


class FuzzImporters(unittest.TestCase):
    @FAST
    @given(st.binary(max_size=2000))
    def test_parse_midi_only_raises_import_error(self, data):
        try:
            songimport.parse_midi(data)
        except songimport.ImportError_:
            pass

    @FAST
    @given(st.binary(max_size=2000))
    def test_parse_midi_with_header_only_raises_import_error(self, data):
        try:
            songimport.parse_midi(b"MThd\x00\x00\x00\x06\x00\x01\x00\x01\x01\xe0" + data)
        except songimport.ImportError_:
            pass

    @FAST
    @given(st.text(max_size=2000))
    def test_from_musicxml_only_raises_value_error(self, text):
        try:
            score.from_musicxml(text)
        except ValueError:
            pass

    @FAST
    @given(st.lists(st.tuples(st.integers(0, 300), st.integers(1, 8), st.integers(0, 127)), min_size=1, max_size=60,
                    unique_by=lambda n: (n[0], n[2])))
    def test_midi_roundtrip_never_drops_notes(self, notes):
        """A song written to MIDI and read back keeps every note: imports are never truncated."""
        try:
            import audio_worker  # needs numpy
        except ImportError:
            self.skipTest("numpy not installed")
        part = [("Piano", 0, 0, [(s / 4, s / 4 + d / 4, p, 90) for s, d, p in notes])]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.mid")
            audio_worker.write_midi(path, 120, part)
            with open(path, "rb") as f:
                midi = songimport.parse_midi(f.read())
        got = sum(len(t["notes"]) for t in midi["tracks"])
        self.assertEqual(got, len(notes))


if __name__ == "__main__":
    unittest.main()
