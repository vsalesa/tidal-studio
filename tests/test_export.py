"""Exportar a WAV con render aislado (server/exportrender.py, timeline.py, tidal/Timeline.ghci).
Ejecuta: python3 -m unittest tests.test_export -v"""
import os
import re
import sys
import tempfile
import threading
import time
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
import exportrender as ex  # noqa: E402
import timeline  # noqa: E402


def ev(w0, w1, **v):
    """Evento tipado como el que sale de parse_typed_event: s=texto, f=decimal, i=entero."""
    vals = {}
    for k, x in v.items():
        vals[k] = ("s", x) if isinstance(x, str) else (("i", x) if isinstance(x, int) else ("f", x))
    return {"w0": float(w0), "w1": float(w1), "p0": float(w0), "p1": float(w1), "v": vals}


class TypedParse(unittest.TestCase):
    def test_types_kept(self):
        line = "TSEVT\tq1\t0.5 0.75\t0.5 0.75\tn=n:60.0;gain=f:0.9;cut=i:3;s=s:superpiano"
        e = timeline.parse_typed_event(line, "q1")
        self.assertEqual(e["v"]["s"], ("s", "superpiano"))
        self.assertEqual(e["v"]["n"], ("n", 60.0))
        self.assertEqual(e["v"]["gain"], ("f", 0.9))
        self.assertEqual(e["v"]["cut"], ("i", 3))
        self.assertEqual((e["w0"], e["w1"]), (0.5, 0.75))

    def test_no_whole_or_other_tag(self):
        self.assertIsNone(timeline.parse_typed_event("TSEVT\tq1\t\t0 1\ts=s:bd", "q1"))
        self.assertIsNone(timeline.parse_typed_event("TSEVT\tq2\t0 1\t0 1\ts=s:bd", "q1"))

    def test_old_parser_untouched(self):
        e = timeline.parse_event("TSEV\tq1\t0 0.5\t0 0.5\t1,1,3,1\ts=bd;gain=0.5", "q1")
        self.assertEqual(e["v"], {"s": "bd", "gain": 0.5})

    def test_onsets_only(self):
        whole = ev(0, 1, s="a")
        frag = {"w0": -0.5, "w1": 0.5, "p0": 0.0, "p1": 0.5, "v": {}}   # empezó antes del tramo
        self.assertEqual(ex.onsets([whole, frag]), [whole])


class Schedule(unittest.TestCase):
    def test_seconds_orbit_cps_delta(self):
        cps = 0.5
        te = {"d1": [ev(0, 0.5, s="bd"), ev(1.5, 2, s="sn", gain=0.8), ev(4, 4.5, s="late")],
              "d3": [ev(1, 2, s="hh")]}
        sch = ex.build_schedule(te, cps, base_orbit=13, n_orbits=12, cycles=4)
        self.assertEqual([e["track"] for e in sch], ["d1", "d3", "d1"])      # la nota del ciclo 4 queda fuera
        self.assertAlmostEqual(sch[0]["t"], 0.0)
        self.assertAlmostEqual(sch[1]["t"], 2.0)                              # ciclo 1 / 0.5 cps
        self.assertAlmostEqual(sch[2]["t"], 3.0)
        self.assertEqual([e["orbit"] for e in sch], [13, 15, 13])             # dK -> base + K - 1
        self.assertAlmostEqual(sch[0]["delta"], 1.0)
        self.assertEqual(sch[0]["cps"], cps)

    def test_event_line_types(self):
        line = ex.event_line({"t": 1.0, "orbit": 14, "cycle": 0.5, "cps": 0.5, "delta": 0.25,
                              "v": {"s": ("s", "bd"), "n": ("n", 3.0), "cut": ("i", 1), "orbit": ("i", 0), "cps": ("f", 9.0)}})
        cols = line.split("\t")
        self.assertEqual(cols[:5], ["1.000000", "14", "0.500000", "0.500000", "0.250000"])
        self.assertEqual(sorted(cols[5:]), ["cut=i:1", "n=n:3.0", "s=s:bd"])   # orbit/cps de Tidal no pisan los nuestros

    def test_write_events(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "e.tsv")
            n = ex.write_events(p, ex.build_schedule({"d1": [ev(0, 1, s="bd")]}, 0.5, 13, 12, 1))
            self.assertEqual(n, 1)
            with open(p) as f:
                self.assertEqual(len(f.read().splitlines()), 1)


class Tail(unittest.TestCase):
    def sched(self, **v):
        return ex.build_schedule({"d1": [ev(0, 1, s="bd", **v)]}, 0.5, 13, 12, 1)

    def test_base(self):
        self.assertEqual(ex.tail_for(self.sched(), 1, 0.5), 1.5)

    def test_reverb_and_delay(self):
        self.assertEqual(ex.tail_for(self.sched(room=0.3, size=0.4), 1, 0.5), 3.0)
        self.assertEqual(ex.tail_for(self.sched(room=0.9, size=0.9), 1, 0.5), 4.0)
        self.assertEqual(ex.tail_for(self.sched(delay=0.5, delaytime=0.4, delayfeedback=0.6), 1, 0.5), 4.0)

    def test_long_note_extends_and_caps(self):
        s = ex.build_schedule({"d1": [ev(0.5, 1.5, s="pad", sustain=5.0)]}, 1.0, 13, 12, 1)
        self.assertGreater(ex.tail_for(s, 1, 1.0), 4.0)
        s = ex.build_schedule({"d1": [ev(0.5, 1.5, s="pad", sustain=50.0)]}, 1.0, 13, 12, 1)
        self.assertEqual(ex.tail_for(s, 1, 1.0), ex.TAIL_MAX)


class Periods(unittest.TestCase):
    W, CAP = 64, 32

    def track(self, f, cycles=64):
        out = []
        for c in range(cycles):
            out += f(c)
        return out

    def test_every_cycle_is_1(self):
        t = self.track(lambda c: [ev(c, c + .5, s="bd"), ev(c + .5, c + 1, s="sn")])
        self.assertEqual(ex.find_period(t, self.W, self.CAP), 1)

    def test_alternation_3(self):
        names = ["a", "b", "c"]
        t = self.track(lambda c: [ev(c, c + 1, s=names[c % 3])])
        self.assertEqual(ex.find_period(t, self.W, self.CAP), 3)

    def test_mask_8(self):
        t = self.track(lambda c: [ev(c, c + 1, s="bd")] if (c % 8) < 4 else [])
        self.assertEqual(ex.find_period(t, self.W, self.CAP), 8)

    def test_every_n_longer_than_window_half_is_none(self):
        t = self.track(lambda c: [ev(c, c + 1, s="bd", n=1 if c % 40 == 0 else 0)])
        self.assertIsNone(ex.find_period(t, self.W, self.CAP))

    def test_fractional_times_and_floats(self):
        t = self.track(lambda c: [ev(c + 1 / 3, c + 2 / 3, s="x", gain=0.1 + 0.2 * (c % 2))])
        self.assertEqual(ex.find_period(t, self.W, self.CAP), 2)

    def test_silent(self):
        self.assertEqual(ex.find_period([], self.W, self.CAP), 1)

    def test_random_flagged_and_excluded(self):
        t = self.track(lambda c: [ev(c, c + 1, s="bd")])
        self.assertEqual(ex.classify("d1", 's "bd*8" # degradeBy 0.3', t, self.W, self.CAP)["kind"], "random")
        self.assertEqual(ex.classify("d1", 'sometimes (# speed 2) $ s "bd"', t, self.W, self.CAP)["kind"], "random")
        self.assertEqual(ex.classify("d1", 's "bd? sn"', t, self.W, self.CAP)["kind"], "random")
        self.assertEqual(ex.classify("d1", 's "bd"', t, self.W, self.CAP), {"kind": "period", "period": 1})

    def test_song_length_lcm_and_cap_reporting(self):
        infos = {"d1": {"kind": "period", "period": 3}, "d2": {"kind": "period", "period": 8},
                 "d3": {"kind": "random"}, "d4": {"kind": "exceeds"}}
        r = ex.song_length(infos)
        self.assertEqual(r["cycles"], 24)
        self.assertFalse(r["over"])
        self.assertEqual(r["exceeds"], ["d4"])
        self.assertEqual(r["random"], ["d3"])
        big = ex.song_length({"a": {"kind": "period", "period": 509}, "b": {"kind": "period", "period": 503}})
        self.assertEqual(big["cycles"], 509 * 503)      # no se recorta en silencio
        self.assertTrue(big["over"])
        self.assertEqual(ex.song_length({})["cycles"], 1)


class ExtraAndTempo(unittest.TestCase):
    def test_split_keeps_definitions_skips_actions(self):
        extra = 'let riff = s "bd sn"\n    other = 1\n\nhush\nd1 $ s "x"\nimport Data.Char\nonce $ s "kick"\nf x = x + 1'
        keep, skipped = ex.split_extra(extra)
        self.assertEqual(len(keep), 3)
        self.assertIn("    other = 1", keep[0])
        self.assertEqual(len(skipped), 3)

    def test_setcps_in_extra(self):
        cps, w = ex.tempo_warnings([{"id": "d1", "code": 's "bd"'}], "setcps (90/60/4)", 120, "en")
        self.assertAlmostEqual(cps, 0.375)
        self.assertEqual(len(w), 1)
        cps, w = ex.tempo_warnings([{"id": "d1", "code": 's "bd" # cps 2'}], "", 120, "es")
        self.assertAlmostEqual(cps, 0.5)
        self.assertEqual(len(w), 1)
        self.assertEqual(ex.tempo_warnings([], "", 120, "es")[1], [])

    def test_timeline_has_all_boot_params(self):
        pat = re.compile(r'^\s*(?:let\s+)?(\w+) = pF "(\w+)"', re.M)
        with open(os.path.join(ROOT, "tidal", "BootTidal.hs"), encoding="utf-8") as f:
            boot = {m.group(1) for m in pat.finditer(f.read())}
        with open(os.path.join(ROOT, "tidal", "Timeline.ghci"), encoding="utf-8") as f:
            tl = f.read()
        have = {m.group(1) for m in pat.finditer(tl)}
        self.assertTrue(boot)
        self.assertEqual(boot - have, set())
        tl.encode("ascii")  # GHCi deja de leer un script que no puede decodificar


class Wav(unittest.TestCase):
    def test_trim_head_and_info(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.wav")
            with wave.open(p, "wb") as w:
                w.setnchannels(2); w.setsampwidth(3); w.setframerate(1000)
                w.writeframes(b"\x00" * 6 * 100 + b"\x01\x00\x00" * 2 * 400)
            self.assertEqual(ex.wav_info(p)["frames"], 500)
            ex.wav_trim_head(p, 100)
            i = ex.wav_info(p)
            self.assertEqual((i["frames"], i["width"], i["channels"], i["rate"]), (400, 3, 2, 1000))
            self.assertEqual(ex.wav_trim_head(p, 0), 0)


class FakeTL:
    """Línea de tiempo falsa: reparte 4 notas por ciclo; d9 «no compila»."""
    def __init__(self, ok=True):
        self.lock = threading.RLock(); self.proc = object(); self.reason = ""; self.ok = ok; self.defined = []
        self.calls = []

    def _start(self):
        return self.ok

    def define(self, blocks):
        self.defined += blocks
        return ["error: boom"] if any("bad" in b for b in blocks) else []

    def _ask(self, code, a, b, timeout=0, typed=False):
        self.calls.append((code, a, b, typed))
        if "broken" in code:
            return {"ok": False, "error": "Variable not in scope: broken"}
        evs = [ev(c + q / 4, c + (q + 1) / 4, s="bd") for c in range(a, b) for q in range(4)]
        return {"ok": True, "events": evs}


class FakeEngine:
    tracks = 12

    def __init__(self, ready=True, result=None):
        self.ready, self.result, self.sent = ready, result, None

    def export_ready(self):
        return self.ready

    def export_render(self, ev_path, wav, secs):
        with open(ev_path) as f:
            self.sent = (ev_path, wav, secs, f.read().splitlines())
        if self.result and self.result.get("ok"):
            with wave.open(wav, "wb") as w:
                w.setnchannels(2); w.setsampwidth(3); w.setframerate(1000)
                w.writeframes(b"\x00" * 6 * int(secs * 1000))
        return True

    def export_wait(self, t):
        return self.result


def wait_state(jobs, jid, states, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        st = jobs.status(jid)
        if st["state"] in states:
            return st
        time.sleep(0.02)
    raise AssertionError(jobs.status(jid))


class Queries(unittest.TestCase):
    def test_chunks_no_event_limit(self):
        tl = FakeTL()
        evs, errs, warns, fail = ex.query_tracks(tl, [{"id": "d1", "code": 's "bd*4"'}], "", 40, 16, "en")
        self.assertEqual((errs, fail), ({}, ""))
        self.assertEqual([(a, b) for _, a, b, _ in tl.calls], [(0, 16), (16, 32), (32, 40)])
        self.assertTrue(all(t for *_, t in tl.calls))
        self.assertEqual(len(evs["d1"]), 160)

    def test_errors_name_the_track(self):
        evs, errs, _, fail = ex.query_tracks(FakeTL(), [{"id": "d1", "code": 's "x"'}, {"id": "d3", "code": "broken"}], "", 4, 16, "en")
        self.assertIn("d3", errs)
        self.assertIn("d3: Variable not in scope", ex.fmt_track_errors(errs, "en"))

    def test_no_ghci(self):
        tl = FakeTL(ok=False); tl.reason = "no-ghci"
        _, _, _, fail = ex.query_tracks(tl, [{"id": "d1", "code": "x"}], "", 4, 16, "es")
        self.assertIn("GHCi", fail)

    def test_extra_compile_error(self):
        _, _, _, fail = ex.query_tracks(FakeTL(), [{"id": "d1", "code": "x"}], "let bad = 1", 4, 16, "en")
        self.assertIn("extra code", fail)


class Api(unittest.TestCase):
    def setUp(self):
        self.jobs = ex.Jobs()
        self.tmp = tempfile.mkdtemp()

    def start(self, engine, data, tl=None):
        base = {"tracks": [{"id": "d1", "code": 's "bd*4"'}, {"id": "d2", "code": 's "hh*8" # room 0.5'}], "bpm": 120, "cycles": 2, "name": "Mi Canción", "lang": "en"}
        base.update(data)
        return ex.api_start(base, tl or FakeTL(), engine, self.tmp, lambda s: "mi-cancion", self.jobs)

    def test_simulation_is_error(self):
        body, code = self.start(FakeEngine(ready=False), {})
        self.assertEqual(code, 400)
        self.assertIn("simulation", body["error"])
        body, _ = self.start(FakeEngine(ready=False), {"lang": "es"})
        self.assertIn("simulación", body["error"])

    def test_validation(self):
        eng = FakeEngine()
        self.assertEqual(self.start(eng, {"cycles": 0})[1], 400)
        self.assertEqual(self.start(eng, {"cycles": 5000})[1], 400)
        self.assertEqual(self.start(eng, {"tracks": []})[1], 400)

    def test_full_render(self):
        eng = FakeEngine(result={"ok": True, "late": 0})
        body, code = self.start(eng, {})
        self.assertEqual(code, 200)
        st = wait_state(self.jobs, body["id"], ("done", "error"))
        self.assertEqual(st["state"], "done", st)
        # 2 ciclos a 0.5 cps = 4 s + cola base 1.5 s
        self.assertAlmostEqual(eng.sent[2], 5.5)
        self.assertEqual(len(eng.sent[3]), 2 * 4 * 2)
        self.assertEqual(eng.sent[3][0].split("\t")[1], "13")   # d1 -> primera órbita de exportación
        self.assertAlmostEqual(st["seconds"], 5.5, places=1)
        self.assertFalse([f for f in os.listdir(self.tmp) if f.endswith(".tsv")])   # el archivo de notas se borra
        self.assertTrue(os.path.exists(os.path.join(self.tmp, st["name"])))

    def test_compile_error_reported(self):
        body, _ = self.start(FakeEngine(result={"ok": True}), {"tracks": [{"id": "d1", "code": 's "bd"'}, {"id": "d4", "code": "broken"}]})
        st = wait_state(self.jobs, body["id"], ("done", "error"))
        self.assertEqual(st["state"], "error")
        self.assertIn("d4", st["error"])

    def test_sc_failure(self):
        body, _ = self.start(FakeEngine(result={"ok": False, "error": "busy"}), {})
        st = wait_state(self.jobs, body["id"], ("done", "error"))
        self.assertEqual(st["state"], "error")
        self.assertIn("busy", st["error"])

    def test_length_job(self):
        body, code = ex.api_length({"tracks": [{"id": "d1", "code": 's "bd*4"'}, {"id": "d2", "code": "broken"}, {"id": "d3", "code": 's "bd" # degradeBy 0.3'}], "lang": "en"}, FakeTL(), self.jobs)
        self.assertEqual(code, 200)
        st = wait_state(self.jobs, body["id"], ("done", "error"), 30)
        self.assertEqual(st["state"], "done", st)
        self.assertEqual(st["tracks"]["d1"], {"kind": "period", "period": 1})
        self.assertEqual(st["tracks"]["d2"]["kind"], "error")
        self.assertEqual(st["tracks"]["d3"]["kind"], "random")
        self.assertEqual(st["cycles"], 1)

    def test_status_unknown(self):
        self.assertEqual(ex.api_status("nope", self.jobs)[1], 404)


if __name__ == "__main__":
    unittest.main()


class FadeOut(unittest.TestCase):
    RATE = 1000

    def _wav(self, d, width=2, secs=4, hit=None):
        """WAV estéreo constante a máximo; «hit» = muestra (frame) donde hay un golpe reconocible (valor distinto)."""
        p = os.path.join(d, "t.wav")
        top = (1 << (8 * width - 1)) - 1
        enc = lambda v: v.to_bytes(width, "little", signed=True) * 2  # noqa: E731
        with wave.open(p, "wb") as w:
            w.setnchannels(2); w.setsampwidth(width); w.setframerate(self.RATE)
            w.writeframes(b"".join(enc(top // 3 if hit is not None and i >= hit and i < hit + 20 else top)
                                   for i in range(secs * self.RATE)))
        return p, top

    def _read(self, p):
        with wave.open(p, "rb") as r:
            return r.readframes(r.getnframes())

    def test_auto_only_on_tail(self):
        self.assertEqual(ex.auto_fade(64, 1.5), 1.5)      # 15 % = 8 s, pero la cola real es 1,5 s
        self.assertEqual(ex.auto_fade(40, 20), 6.0)       # 15 % de 40 s
        self.assertEqual(ex.auto_fade(400, 20), 8.0)      # tope
        self.assertEqual(ex.auto_fade(10, 20), 2.0)       # mínimo
        self.assertEqual(ex.auto_fade(40, 0.1), 0.0)      # sin cola útil
        self.assertEqual(ex.auto_fade(40, 0.0), 0.0)

    def test_resolve(self):
        self.assertEqual(ex.resolve_fade("off", 10, 12), 0.0)
        self.assertEqual(ex.resolve_fade(0, 10, 12), 0.0)
        self.assertEqual(ex.resolve_fade(3, 10, 12), 3.0)
        self.assertEqual(ex.resolve_fade(None, 64, 65.5), 1.5)
        self.assertEqual(ex.resolve_fade("auto", 64, 64.0), 0.0)
        with self.assertRaises(ValueError):
            ex.resolve_fade("abc", 10, 12)

    def test_regression_32_cycles_120bpm(self):
        """32 ciclos a 120 BPM (cps 0,5 → 64 s) + 1,5 s de cola: el golpe justo antes del final musical queda intacto con Auto."""
        rate = self.RATE
        cps = 120 / 60.0 / 4.0                  # igual que tempo_warnings: 0,5 ciclos/s
        music_end = 32 / cps
        self.assertEqual(music_end, 64.0)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.wav")
            total = int((music_end + 1.5) * rate)
            hit = int(music_end * rate) - 50    # golpe justo antes del final musical
            top = 30000
            frames = b"".join((top // 3 if hit <= i < hit + 20 else top).to_bytes(2, "little", signed=True) * 2 for i in range(total))
            with wave.open(p, "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(frames)
            orig = self._read(p)
            f = ex.resolve_fade("auto", 32 / cps, total / rate)
            self.assertEqual(f, 1.5)            # solo la cola; antes eran 8 s empezando 6,5 s antes
            ex.wav_fade_out(p, f)
            after = self._read(p)
            m = int(music_end * rate) * 4       # bytes hasta el final musical
            self.assertEqual(after[:m], orig[:m])                  # música y golpe: mismas muestras exactas
            self.assertNotEqual(after[m:], orig[m:])               # la cola sí baja
            # Sin fundido: idéntico a todo el WAV
            p2 = os.path.join(d, "r2.wav")
            with wave.open(p2, "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(frames)
            ex.wav_fade_out(p2, ex.resolve_fade("off", 32 / cps, total / rate))
            self.assertEqual(self._read(p2), orig)
            self.assertEqual(after[:m], self._read(p2)[:m])
            # Personalizado: 8 s sí entran en la música y atenúan el golpe
            p3 = os.path.join(d, "r3.wav")
            with wave.open(p3, "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(frames)
            ex.wav_fade_out(p3, ex.resolve_fade(8, 32 / cps, total / rate))
            c = self._read(p3)
            self.assertNotEqual(c[:m], orig[:m])
            i = hit * 4
            self.assertLess(abs(int.from_bytes(c[i:i + 2], "little", signed=True)), abs(int.from_bytes(orig[i:i + 2], "little", signed=True)))

    def test_fade_applied_widths(self):
        for width in (2, 3, 4):
            with tempfile.TemporaryDirectory() as d:
                p, top = self._wav(d, width)
                self.assertEqual(ex.wav_fade_out(p, 2.0), 2.0)
                raw = self._read(p)
                fs = 2 * width
                val = lambda i: abs(int.from_bytes(raw[i * fs:i * fs + width], "little", signed=True))  # noqa: E731
                self.assertEqual(val(100), top)
                self.assertEqual(val(1999), top)
                self.assertLess(val(3000), top * 0.6)
                self.assertEqual(val(3999), 0)

    def test_no_fade(self):
        with tempfile.TemporaryDirectory() as d:
            p, top = self._wav(d)
            before = self._read(p)
            self.assertEqual(ex.wav_fade_out(p, 0), 0.0)
            self.assertEqual(self._read(p), before)
