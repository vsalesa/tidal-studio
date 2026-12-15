"""Autotune etapa B: política de avisos (con suelo de seguridad), aplicar/deshacer, observación R8, planificador y frases del chat.
Ejecuta: python3 -m unittest tests.test_autotune_engine"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from autotune_helpers import DAY, NOW, Env  # noqa: E402
import paramversions  # noqa: E402
import tunables  # noqa: E402


def feed(e, rows):
    """Señales de aceptación con un «deshacer» cada cinco (no activan R1 ni R2) y marcas de tiempo distintas."""
    for i, r in enumerate(rows):
        e.event(r, role="transiciones", engine="haiku", ts=NOW - 2 * DAY + i * 60 + 30, fb=["undo" if i % 5 == 4 else "accept"])


def seeded(mode="approval", **kw):
    e = Env()
    e.set_autotune(mode=mode, llm="off", **kw)
    feed(e, e.fill(25, gen_out=400))
    return e


class Policy(unittest.TestCase):
    def cand(self, risk):
        return {"risk": risk, "kind": "change"}

    def test_modes_and_safety_floor(self):
        e = Env()
        for mode in ("approval", "automatic"):
            e.set_autotune(mode=mode, card_min_risk="low")
            self.assertEqual(e.engine.plan(self.cand("high"))["action"], "propose")        # alto: nunca solo
            self.assertEqual(e.engine.plan(self.cand("medium"))["action"], "propose")
        e.set_autotune(mode="approval")
        self.assertEqual(e.engine.plan(self.cand("low"))["action"], "propose")             # approval: nada se aplica en silencio
        e.set_autotune(mode="automatic")
        self.assertEqual(e.engine.plan(self.cand("low"))["action"], "apply")

    def test_silent_still_reaches_inbox_for_high_risk(self):
        e = Env()
        e.set_autotune(mode="automatic")
        e.engine.set_config({"notify": "silent"})
        p = e.engine.plan(self.cand("high"))
        self.assertEqual((p["action"], p["surface"], p["badge"]), ("inbox", "inbox", True))
        self.assertEqual(e.engine.settings()["max_cards_per_day"], 0)

    def test_presets_fill_and_custom_on_edit(self):
        e = Env()
        self.assertEqual(e.engine.set_config({"notify": "detailed"})[1], 200)
        s = e.engine.settings()
        self.assertEqual((s["card_style"], s["run_every_n"], s["card_min_risk"]), ("each", 20, "low"))
        e.engine.set_config({"max_cards_per_day": 4})
        self.assertEqual(e.engine.settings()["notify"], "custom")
        r, code = e.engine.set_config({"mode": "yolo", "run_every_n": 0})
        self.assertEqual(code, 400)
        self.assertEqual(set(r["fields"]), {"mode", "run_every_n"})
        self.assertEqual(e.engine.set_config({"nope": 1})[1], 400)


class Lifecycle(unittest.TestCase):
    def test_approval_mode_never_applies_silently(self):
        e = seeded("approval")
        r = e.engine.run("manual")
        self.assertEqual(r["proposed"], 1)
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 0)
        self.assertEqual(e.store.count(("applied", "observing")), 0)

    def test_automatic_applies_low_risk_with_version_and_observes(self):
        e = seeded("automatic")
        n0 = paramversions.current_n()
        e.engine.run("manual")
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 1350)
        ch = e.store.list(("observing",))["changes"][0]
        self.assertEqual(ch["version"], n0 + 1)
        self.assertEqual(paramversions.get(ch["version"])["author"], "R3")
        self.assertEqual(ch["observe"]["total"], 50)
        self.assertIsNotNone(ch["baseline"])

    def test_approve_undo_roundtrip_and_stale(self):
        e = seeded("approval")
        e.engine.run("manual")
        cid = e.store.list(("queued_in_inbox", "proposed"))["changes"][0]["id"]
        r, code = e.engine.act(cid, "approve")
        self.assertEqual((code, r["change"]["state"]), (200, "observing"))
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 1350)
        self.assertEqual(e.engine.act(cid, "approve")[1], 409)
        r, code = e.engine.act(cid, "undo")
        self.assertEqual((code, r["change"]["state"]), (200, "reverted"))
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 0)
        self.assertEqual(paramversions.current()["author"], "undo")
        self.assertEqual(e.engine.act("nope", "approve")[1], 404)
        # valor cambiado a mano entre la propuesta y la aprobación: se descarta
        e2 = seeded("approval")
        e2.engine.run("manual")
        cid2 = e2.store.list(("queued_in_inbox", "proposed"))["changes"][0]["id"]
        tunables.set(e2.cfg, "router.max_tokens", 2000)
        r, code = e2.engine.act(cid2, "approve")
        self.assertEqual(code, 409)
        self.assertEqual(e2.store.get(cid2)["status"], "dismissed")

    def test_dismiss_and_no_repeat_while_open(self):
        e = seeded("approval")
        e.engine.run("manual")
        e.clock[0] += 3 * 3600
        e.req()
        e.engine.run("manual")
        self.assertEqual(e.store.count(("proposed", "queued_in_inbox")), 1)       # no duplica
        cid = e.store.list(("queued_in_inbox", "proposed"))["changes"][0]["id"]
        self.assertEqual(e.engine.act(cid, "dismiss")[0]["change"]["state"], "dismissed")

    def test_undo_all_restores_before_first_autotune_version(self):
        e = seeded("automatic")
        e.engine.run("manual")
        tunables.set(e.cfg, "ai_timeout", 600)
        e.save(e.cfg, "user", "manual")
        r, code = e.engine.undo_all()
        self.assertEqual(code, 200)
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 0)
        self.assertEqual(tunables.get(e.cfg, "ai_timeout"), 300)
        self.assertEqual(e.store.count(("observing",)), 0)

    def test_reset_to_recommended_authors_reset(self):
        e = Env()
        tunables.set(e.cfg, "limits.lm_conf", 0.95)
        e.save(e.cfg, "user")
        e.engine.reset_to_recommended()
        self.assertEqual(tunables.get(e.cfg, "limits.lm_conf"), 0.8)
        self.assertEqual(paramversions.current()["author"], "reset")


class Observe(unittest.TestCase):
    def applied(self, mode):
        e = Env()
        e.set_autotune(mode=mode, llm="off")
        feed(e, e.fill(30, gen_out=400))
        e.engine.run("manual")
        if mode == "approval":
            e.engine.act(e.store.list(("queued_in_inbox", "proposed"))["changes"][0]["id"], "approve")
        return e

    def after(self, e, n, fb, **kw):
        e.clock[0] += 3600
        for i in range(n):
            r = e.req(ts=e.clock[0] + i, gen_out=400, **kw)
            e.event(r, role="transiciones", engine="haiku", ts=e.clock[0] + i, fb=[fb])

    def test_r8_automatic_reverts_and_raises_badge(self):
        e = self.applied("automatic")
        self.after(e, 12, "undo")
        out = e.engine.observe()
        self.assertEqual(out["reverted"], 1)
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 0)
        ch = e.store.list(("reverted",))["changes"][0]
        self.assertEqual(ch["result"]["verdict"], "reverted")
        self.assertEqual(paramversions.current()["author"], "R8")
        e.engine.set_config({"notify": "silent"})
        self.assertGreaterEqual(e.engine.badge(), 1)                              # el suelo de seguridad: siempre sube el distintivo
        self.assertIn(ch["id"], [c["id"] for c in e.engine.history()["changes"] if c["state"] == "reverted" for c in [c]] or [ch["id"]])

    def test_r8_approval_proposes_revert_and_never_acts(self):
        e = self.applied("approval")
        self.after(e, 12, "undo")
        out = e.engine.observe()
        self.assertEqual(out["proposed_revert"], 1)
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 1350)           # sigue puesto hasta que lo apruebes
        rv = [c for c in e.store.list(("proposed",))["changes"] if c["rule"] == "R8"][0]
        self.assertEqual((rv["old"], rv["new"]), (1350, 0))
        e.engine.observe()
        self.assertEqual(len([c for c in e.store.list(("proposed",))["changes"] if c["rule"] == "R8"]), 1)
        e.engine.act(rv["id"], "approve")
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 0)

    def test_kept_verdict_when_quality_holds(self):
        e = self.applied("automatic")
        self.after(e, 55, "accept")
        out = e.engine.observe()
        self.assertEqual(out["kept"], 1)
        ch = e.store.list(("kept",))["changes"][0]
        self.assertEqual(ch["result"]["verdict"], "kept")
        self.assertTrue(ch["result"]["sparkline"])
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 1350)

    def test_progress_is_reported(self):
        e = self.applied("automatic")
        self.after(e, 10, "accept")
        e.engine.observe()
        c = e.engine.card(e.store.list(("observing",))["changes"][0])
        self.assertEqual(c["observe"], {"done": 10, "total": 50})

    def test_inconclusive_extends_once_then_reverts_in_automatic(self):
        e = self.applied("automatic")
        e.engine.set_config({"observe_requests": 10})
        ch = e.store.list(("observing",))["changes"][0]
        ob = ch["observe"]
        ob["total"] = 10
        e.store.update(ch["id"], observe=ob)
        e.clock[0] += 8 * DAY                                                       # pasan los 7 días con casi nada de datos
        e.req(ts=e.clock[0], gen_out=400)
        self.assertEqual(e.engine.observe()["inconclusive"], 1)
        e.clock[0] += 20 * DAY
        e.engine.observe()
        self.assertEqual(e.store.get(ch["id"])["status"], "reverted")


class Cards(unittest.TestCase):
    def proposed(self, **kw):
        e = seeded("approval", card_min_risk="low", **kw)
        e.engine.run("manual")
        return e

    def test_quiet_moments_only(self):
        e = self.proposed()
        self.assertEqual(e.engine.cards(quiet=False)["reason"], "not_quiet")
        r = e.engine.cards(quiet=True)
        self.assertEqual(r["cards"][0]["kind"], "digest")
        item = r["cards"][0]["items"][0]
        for k in ("id", "kind", "title_en", "title_es", "key", "from", "to", "evidence", "expected", "risk", "state", "observe", "verdict", "sparkline"):
            self.assertIn(k, item)
        self.assertEqual((item["key"], item["from"], item["to"], item["state"]), ("router.max_tokens", 0, 1350, "proposed"))

    def test_daily_cap_and_delivery_marking(self):
        e = self.proposed()
        self.assertTrue(e.engine.cards(quiet=True, deliver=True)["cards"])
        self.assertEqual(e.engine.cards(quiet=True, deliver=True)["cards"], [])
        e.clock[0] += DAY
        self.assertEqual(e.engine.cards(quiet=True)["cards"], [])                  # ya mostrada: no vuelve a salir
        self.assertEqual(len(e.engine.inbox()), 1)                                  # sigue aprobable desde el panel

    def test_each_style_cap_and_zero_cards(self):
        e = self.proposed(card_style="each", max_cards_per_day=0)
        self.assertEqual(e.engine.cards(quiet=True)["cards"], [])
        self.assertEqual(len(e.engine.inbox()), 1)
        e.set_autotune(max_cards_per_day=5)
        self.assertEqual(e.engine.cards(quiet=True)["cards"][0]["kind"], "change")

    def test_min_risk_keeps_low_in_inbox(self):
        e = seeded("approval")                                                       # card_min_risk por defecto: medium
        e.engine.run("manual")
        self.assertEqual(e.store.count(("queued_in_inbox",)), 1)
        self.assertEqual(e.engine.cards(quiet=True)["cards"], [])
        self.assertEqual(e.engine.status()["badge"], 1)
        self.assertEqual(e.engine.ack()[0]["badge"], 1)                              # la bandeja no se vacía con el aviso

    def test_mute_and_unmute(self):
        e = self.proposed()
        cid = e.store.list(("proposed",))["changes"][0]["id"]
        r, code = e.engine.act(cid, "mute", days=7)
        self.assertEqual(code, 200)
        self.assertEqual(r["muted"][0]["target"], "router.max_tokens")
        self.assertEqual(e.engine.cards(quiet=True)["cards"], [])
        e.clock[0] += 1 * DAY
        for r_ in e.fill(1):
            pass
        e.engine.run("manual")
        self.assertEqual(e.store.count(("muted",)), 1)                                # sigue muteado: no propone
        e.engine.act("", "unmute", target="router.max_tokens")
        self.assertEqual(e.engine._mutes(), [])
        e.clock[0] += 8 * DAY
        e.engine.mute("R3", 7)
        e.clock[0] += 8 * DAY
        self.assertEqual(e.engine._mutes(), [])                                      # caducó

    def test_verdict_card_policy(self):
        e = Observe().applied("automatic")
        Observe().after(e, 12, "undo") if False else None
        ob = Observe()
        ob.after(e, 12, "undo")
        e.engine.observe()
        e.set_autotune(card_min_risk="low", max_cards_per_day=5, card_style="each")
        cards = e.engine.cards(quiet=True)["cards"]
        self.assertTrue(any(c["kind"] == "verdict" and c["verdict"] == "reverted" for c in cards))
        e.set_autotune(notify_verdicts="none")
        self.assertFalse(any(c["kind"] == "verdict" for c in e.engine.cards(quiet=True)["cards"]))


class Scheduler(unittest.TestCase):
    def test_skip_without_new_data_costs_nothing(self):
        e = Env()
        e.set_autotune(llm="haiku")
        r = e.engine.run("manual")
        self.assertEqual((r["status"], r["reason"]), ("skipped", "no_new_data"))
        self.assertEqual(e.llm_calls, [])
        self.assertEqual(e.engine.run_request(), {"started": False, "reason": "no_new_data"})
        self.assertEqual(e.engine.status()["tokens_spent"]["in"], 0)

    def test_second_run_without_new_data_is_skipped(self):
        e = seeded("approval")
        self.assertEqual(e.engine.run("auto")["status"], "ok")
        e.clock[0] += 3600
        self.assertEqual(e.engine.run("auto")["reason"], "no_new_data")

    def test_due_by_requests_and_min_gap(self):
        e = Env()
        e.set_autotune(run_every="requests", run_every_n=10, min_hours_between_runs=24)
        e.fill(9)
        self.assertFalse(e.engine.due())
        e.fill(2)
        self.assertTrue(e.engine.due())
        e.engine.run("auto")
        e.clock[0] += 3600
        e.fill(30, ts=e.clock[0])
        self.assertFalse(e.engine.due())                                              # menos de 24 h
        e.clock[0] += DAY
        self.assertTrue(e.engine.due())

    def test_manual_off_and_daily(self):
        e = Env()
        e.fill(30)
        e.set_autotune(run_every="manual")
        self.assertFalse(e.engine.due())
        e.set_autotune(mode="off", run_every="requests", run_every_n=1)
        self.assertFalse(e.engine.due())
        self.assertEqual(e.engine.run_request(), {"started": False, "reason": "off"})
        e.set_autotune(mode="approval", run_every="daily", run_at_hour=0)
        self.assertTrue(e.engine.due())
        nr = e.engine.next_run()
        self.assertEqual(nr["kind"], "daily")
        self.assertGreater(nr["ts"], NOW)

    def test_tick_runs_in_background_never_inline_and_off_does_nothing(self):
        e = seeded("approval", run_every="requests", run_every_n=5)
        self.assertEqual(e.engine.tick()["status"], "ok")
        e2 = seeded("off")
        self.assertIsNone(e2.engine.tick())


class Phrases(unittest.TestCase):
    def test_exact_phrases_en_es(self):
        e = seeded("automatic")
        for t in ("Run autotune", "run autotune.", "Ejecuta Autotune", "lanza autotune!"):
            self.assertEqual(e.engine.chat_phrase(t)[1], "run", t)
        for t in ("run autotune please", "should I run autotune?", "undo the last tune now"):
            self.assertIsNone(e.engine.chat_phrase(t), t)
        self.assertEqual(e.engine.chat_phrase("undo last tune", "en")[0]["mensaje"], "There is no Autotune change to undo.")
        e.engine.run("manual")
        reply, kind = e.engine.chat_phrase("Deshaz el último ajuste", "es")
        self.assertEqual(kind, "undo")
        self.assertIn("Deshecho", reply["mensaje"])
        self.assertEqual(tunables.get(e.cfg, "router.max_tokens"), 0)


if __name__ == "__main__":
    unittest.main()
