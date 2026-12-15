"""Autotune etapa B: recetas (minería, prueba retrospectiva, valores literales, demolición al deshacer), ejemplos locales y caché de respuestas.
Ejecuta: python3 -m unittest tests.test_autotune_learn"""
import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from autotune_helpers import DAY, NOW, Env  # noqa: E402
import autotune_learn as L  # noqa: E402
import autotune_rules as R  # noqa: E402
import router  # noqa: E402

TRACKS = [{"id": "d1", "name": "Bombo", "kind": "percusion", "code": 's "bd*4" # gain 0.9'}, {"id": "d2", "name": "Bajo", "kind": "bajo", "code": 'n "0 3" # s "bass3"'}]
SESS = {"bpm": 100, "tracks": TRACKS}
SPEC = {"template": "pon el lpf del {track} a {num}", "type": "set_param", "param": "lpf", "value_from": "num"}


def reply_lpf(v, tid="d1"):
    code = next(t["code"] for t in TRACKS if t["id"] == tid) + f" # lpf {v}"
    return {"mensaje": "ok", "cambios": {"pistas": [{"id": tid, "codigo": code}]}}


def teach(e, n=6, v_from=800, text="pon el lpf del bombo a {v}", reply=reply_lpf, **kw):
    ids = []
    for i in range(n):
        v = v_from + 100 * i
        rid = f"r{len(e.learn._obs())}-{i}"
        e.learn.observe(rid, text.format(v=v), SESS, reply(v), "es", ts=NOW - 5 * DAY + i, **kw)
        ids.append(rid)
    return ids


class Actions(unittest.TestCase):
    def test_template_and_slots(self):
        self.assertEqual(L.template_of("Pon el LPF del bombo a 800", TRACKS), ("pon el lpf del {track} a {num}", {"track": "d1", "nums": [800.0]}))
        self.assertEqual(L.template_of("pon el tempo a 95", TRACKS)[0], "pon el tempo a {num}")
        self.assertIsNone(L.template_of("pon el lpf del bombo a 800 y sube el bajo", TRACKS)[0])          # dos peticiones
        self.assertIsNone(L.template_of(" ".join(["palabra"] * 20), TRACKS)[0])

    def test_derive_action(self):
        self.assertEqual(L.derive_action(SESS, reply_lpf(800)), {"type": "set_param", "track": "d1", "param": "lpf", "value": 800.0})
        self.assertEqual(L.derive_action(SESS, {"cambios": {"bpm": 90}}), {"type": "set_tempo", "bpm": 90.0})
        self.assertEqual(L.derive_action(SESS, {"cambios": {"pistas": [{"id": "d1", "codigo": 's "bd*8" # gain 0.9'}]}})["type"], "other")    # cambia el patrón
        two = {"cambios": {"pistas": [{"id": "d1", "codigo": 's "bd*4" # gain 0.5 # lpf 300'}]}}
        self.assertEqual(L.derive_action(SESS, two)["type"], "other")                                        # dos parámetros

    def test_resolve_takes_literal_values_only_and_declines_when_unsure(self):
        a = L.resolve(SPEC, "pon el lpf del bombo a 800", TRACKS)
        self.assertEqual((a["track"], a["param"], a["value"]), ("d1", "lpf", 800.0))
        self.assertIsNone(L.resolve(SPEC, "pon el lpf del bombo a 99999", TRACKS))                            # fuera de rango: no se recorta
        self.assertIsNone(L.resolve(SPEC, "pon el lpf a 800", TRACKS))                                        # sin pista
        self.assertIsNone(L.resolve(SPEC, "pon el lpf del bombo", TRACKS))                                    # sin número en el mensaje
        self.assertIsNone(L.resolve(SPEC, "pon el lpf del bombo a 800 800", TRACKS))
        self.assertIsNone(L.resolve({**SPEC, "type": "run_shell"}, "pon el lpf del bombo a 800", TRACKS))     # tipo no ejecutable
        self.assertIsNone(L.resolve({**SPEC, "param": "evil"}, "pon el lpf del bombo a 800", TRACKS))
        self.assertEqual(L.valid_spec({**SPEC, "value_from": "const", "const": 99999})[0], False)
        self.assertEqual(L.valid_spec({**SPEC, "value_from": "const", "const": 900})[0], True)

    def test_reply_respects_locks_and_patterns(self):
        act = {"type": "set_param", "track": "d1", "param": "lpf", "value": 800.0}
        r = L.reply_for("x", act, SESS, "en")
        self.assertEqual(r[3], "recipe:x")
        self.assertIn("# lpf 800", r[0]["cambios"]["pistas"][0]["codigo"])
        self.assertEqual(r[0]["autotune"]["label_en"], "learned recipe")
        locked = {"tracks": [{**TRACKS[0], "lock": {"code": True}}]}
        self.assertIsNone(L.reply_for("x", act, locked))
        pat = {"tracks": [{**TRACKS[0], "code": 's "bd*4" # lpf (range 200 900 sine)'}]}
        self.assertIsNone(L.reply_for("x", act, pat))


class Recipes(unittest.TestCase):
    def test_mining_needs_k_consistent_accepted_answers(self):
        e = Env()
        teach(e, 4)
        self.assertEqual(e.learn.mine_recipes(e.agents), [])                       # < 5
        teach(e, 3, v_from=1500)
        m = e.learn.mine_recipes(e.agents)
        self.assertEqual(len(m), 1)
        self.assertEqual(m[0]["spec"], SPEC)
        self.assertEqual((m[0]["backtest"]["ok"], m[0]["backtest"]["accepted"], m[0]["backtest"]["bad_matches"]), (7, 7, 0))

    def test_recent_unanswered_are_not_yet_accepted(self):
        e = Env()
        for i in range(6):
            e.learn.observe(f"n{i}", f"pon el lpf del bombo a {800 + i}", SESS, reply_lpf(800 + i), "es", ts=NOW - 60)
        self.assertEqual(e.learn.mine_recipes(e.agents), [])                       # menos de 30 minutos sin queja
        for i in range(6):
            e.learn.signal(f"n{i}", "accept")
        self.assertEqual(len(e.learn.mine_recipes(e.agents)), 1)

    def test_undo_or_complaint_match_blocks_the_recipe(self):
        e = Env()
        ids = teach(e, 7)
        e.learn.signal(ids[0], "undo")
        self.assertEqual(e.learn.mine_recipes(e.agents), [])                       # el caso deshecho coincide con la plantilla
        e2 = Env()
        teach(e2, 6)
        e2.learn.observe("bad", "pon el lpf del bombo a 1200", SESS, reply_lpf(1200), "es", ts=NOW - 3 * DAY)
        e2.learn.signal("bad", "complaint")
        self.assertEqual(e2.learn.mine_recipes(e2.agents), [])

    def test_inconsistent_or_non_literal_values_are_not_recipes(self):
        e = Env()
        teach(e, 6, reply=lambda v: reply_lpf(v * 2))                              # la IA pone otro valor: no se deriva del mensaje
        self.assertEqual(e.learn.mine_recipes(e.agents), [])
        e2 = Env()
        teach(e2, 6, text="hazlo mas oscuro en el bombo {v}", reply=lambda v: reply_lpf(1000))   # constante: sí, consistente
        m = e2.learn.mine_recipes(e2.agents)
        self.assertEqual(m[0]["spec"]["value_from"], "const")
        self.assertEqual(m[0]["spec"]["const"], 1000.0)

    def test_backtest_below_90_percent_fails(self):
        e = Env()
        teach(e, 6)
        for i in range(2):                                                          # aceptadas pero que la receta no reproduciría
            e.learn.observe(f"odd{i}", f"pon el lpf del bombo a {500 + i}", SESS, reply_lpf(7000), "es", ts=NOW - 3 * DAY)
        self.assertEqual(e.learn.mine_recipes(e.agents), [])

    def test_full_cycle_propose_approve_serve_demote(self):
        e = Env()
        e.set_autotune(mode="approval", llm="off", card_min_risk="low")
        teach(e, 6)
        e.fill(1)
        r = e.engine.run("manual")
        self.assertEqual(r["proposed"], 1)
        ch = e.store.list(("proposed", "queued_in_inbox"), kind="recipe")["changes"][0]
        card = e.engine.card(ch)
        self.assertEqual((card["kind"], card["risk"], card["key"].startswith("recipe:")), ("recipe", "medium", True))
        self.assertIn("backtest 6/6", card["expected"])
        self.assertIsNone(e.learn.serve_recipe("pon el lpf del bombo a 650", SESS))      # aún no aprobada
        self.assertEqual(e.engine.act(ch["id"], "approve")[1], 200)
        out = e.learn.serve_recipe("pon el lpf del bombo a 650", SESS, "es")
        self.assertTrue(out[3].startswith("recipe:"))
        self.assertIn("# lpf 650", out[0]["cambios"]["pistas"][0]["codigo"])
        self.assertIsNone(e.learn.serve_recipe("pon el lpf del bombo a 650000", SESS))
        self.assertEqual(e.engine.recipes_view()["active"][0]["hits"], 1)
        # el hook de router.exact_command va después de volumen y órdenes rápidas
        old = router.LEARNED_HOOK
        router.LEARNED_HOOK = e.engine.serve_learned
        try:
            self.assertTrue(router.exact_command("pon el lpf del bombo a 650", SESS, "es")[3].startswith("recipe:"))
            self.assertEqual(router.exact_command("sube el volumen del bombo", SESS, "es")[3], "set-volume")      # el analizador de siempre gana
            self.assertIsNone(router.exact_command("cuéntame un chiste", SESS, "es"))
        finally:
            router.LEARNED_HOOK = old
        # deshacer sobre una respuesta de receta → demolida a propuesta
        e.engine.served("req-1", out[3], "pon el lpf del bombo a 650", SESS, out[0], "es")
        e.learn.signal("req-1", "undo")
        self.assertIsNone(e.learn.serve_recipe("pon el lpf del bombo a 650", SESS))
        self.assertEqual(e.store.get(ch["id"])["status"], "proposed")
        self.assertEqual(e.engine.recipes_view()["demoted"][0]["id"], e.engine.recipes_view()["recipes"][0]["id"])
        self.assertEqual(e.learn.mine_recipes(e.agents), [])                          # no se vuelve a proponer sin datos nuevos

    def test_complaint_message_demotes_last_served(self):
        e = Env()
        e.set_autotune(llm="off", card_min_risk="low")
        teach(e, 6)
        e.fill(1)
        e.engine.run("manual")
        ch = e.store.list(("proposed", "queued_in_inbox"), kind="recipe")["changes"][0]
        e.engine.act(ch["id"], "approve")
        out = e.learn.serve_recipe("pon el lpf del bombo a 650", SESS)
        e.engine.served("req-2", out[3], "pon el lpf del bombo a 650", SESS, out[0], "es")
        self.assertEqual(e.engine.on_user_message("hola"), [])
        self.assertEqual(e.engine.on_user_message("eso suena mal"), ["recipe"])
        self.assertIsNone(e.learn.serve_recipe("pon el lpf del bombo a 650", SESS))

    def test_gate_recomputes_backtest_and_rejects_tampered_evidence(self):
        e = Env()
        e.set_autotune(llm="off")
        teach(e, 6)
        ctx = R.Ctx(e.load(), e.ledger, e.agents, e.store, "0.38.4", NOW)
        cands = e.engine.recipe_candidates(ctx)
        self.assertEqual(len(cands), 1)
        self.assertEqual(e.engine.gate_recipe(ctx, cands[0], {"accepted": 0}), (True, ""))
        bad = copy.deepcopy(cands[0])
        bad["evidence"][1]["value"] = 99
        self.assertFalse(e.engine.gate_recipe(ctx, bad, {"accepted": 0})[0])
        bad2 = copy.deepcopy(cands[0])
        bad2["new"] = {**SPEC, "param": "evil"}
        self.assertFalse(e.engine.gate_recipe(ctx, bad2, {"accepted": 0})[0])

    def test_tempo_recipe(self):
        e = Env()
        for i in range(6):
            e.learn.observe(f"t{i}", f"ajusta el tempo a {90 + i}", SESS, {"cambios": {"bpm": 90 + i}}, "es", ts=NOW - 5 * DAY + i)
        m = e.learn.mine_recipes(e.agents)
        self.assertEqual(m[0]["spec"]["type"], "set_tempo")
        rid = e.learn.add_recipe(m[0]["spec"], m[0]["backtest"])
        e.learn.set_recipe_status(rid, "active")
        self.assertEqual(e.learn.serve_recipe("ajusta el tempo a 100", SESS)[0]["cambios"]["bpm"], 100)
        self.assertIsNone(e.learn.serve_recipe("ajusta el tempo a 500", SESS))             # fuera de 40-220
        self.assertIsNone(e.learn.serve_recipe("ajusta el tempo a 100", {"bpm_lock": True, "tracks": TRACKS}))

    def test_code_rule_suggestions_are_developer_only(self):
        e = Env()
        for i in range(6):
            e.learn.observe(f"s{i}", "haz que suene mas amplio el bajo", SESS, {"mensaje": "x", "cambios": {"pistas": [{"id": "d2", "codigo": f's "x{i}"'}]}}, "es", ts=NOW - 5 * DAY + i)
        sug = e.engine.recipes_view()["code_rule_suggestions"]
        self.assertEqual(sug[0]["count"], 6)
        self.assertEqual(e.learn.mine_recipes(e.agents), [])


class FewShotAndCache(unittest.TestCase):
    def test_few_shot_library_scrubbed_capped_recent_first(self):
        e = Env()
        for i in range(30):
            e.learn.observe(f"f{i}", f"mensaje de ejemplo {i} contacto a@b.com", SESS, reply_lpf(500 + i), "es", role="eq_volumen_reverb", ts=NOW - 5 * DAY + i)
        self.assertEqual(e.learn.refresh_fewshot(e.agents), 30)
        ex = e.learn.examples("eq_volumen_reverb", 3)
        self.assertEqual(len(ex), 3)
        self.assertIn("29", ex[0]["user"])
        self.assertNotIn("a@b.com", json.dumps(ex))
        self.assertEqual(len(e.learn.examples("eq_volumen_reverb", 100)), 20)            # tope
        self.assertTrue(e.engine.few_shot("eq_volumen_reverb").startswith("\n\nEjemplos"))
        self.assertEqual(e.engine.few_shot("bombo_caja"), "")
        e.learn.signal("f29", "undo")
        e.learn.refresh_fewshot(e.agents)

    def teach_question(self, e, text="¿Qué es un LFO?", n=1):
        e.learn.observe("q1", text, SESS, {"mensaje": "Un LFO es un oscilador de baja frecuencia que modula otros parámetros.", "explicacion": "x"}, "es", ts=NOW - 5 * DAY)
        return e.learn.refresh_cache(e.agents)

    def test_cache_serves_identical_normalised_question_with_label(self):
        e = Env()
        self.assertEqual(self.teach_question(e), 1)
        r = e.learn.serve_cache("que es un lfo", SESS, "es")
        self.assertEqual(r[3], "answer-cache")
        self.assertEqual(r[0]["autotune"]["label_en"], "from cache")
        self.assertIn("oscilador", r[0]["mensaje"])
        self.assertIsNone(e.learn.serve_cache("¿Qué es un LFO en mi canción?", SESS, "es"))
        self.assertIsNone(e.learn.serve_cache("what is an lfo", SESS, "en"))

    def test_cache_invalidated_on_app_version_change_and_on_complaint(self):
        e = Env()
        self.teach_question(e)
        e.learn.app_version = "0.39.0"
        self.assertIsNone(e.learn.serve_cache("que es un lfo", SESS))
        self.assertEqual(e.learn.cache_stats()["valid"], 0)
        e2 = Env()
        self.teach_question(e2)
        r = e2.learn.serve_cache("que es un lfo", SESS)
        e2.engine.served("c1", "answer-cache", "que es un lfo", SESS, r[0], "es")
        e2.engine.on_user_message("eso es falso, wrong")
        self.assertIsNone(e2.learn.serve_cache("que es un lfo", SESS))

    def test_only_unrejected_accepted_questions_are_cached(self):
        e = Env()
        e.learn.observe("q2", "¿Qué es un LFO?", SESS, {"mensaje": "x" * 50}, "es", ts=NOW - 5 * DAY)
        e.learn.signal("q2", "complaint")
        self.assertEqual(e.learn.refresh_cache(e.agents), 0)
        e.learn.observe("q3", "¿Qué es un LFO?", SESS, {"mensaje": "x" * 50}, "es", ts=NOW - 60)     # muy reciente
        self.assertEqual(e.learn.refresh_cache(e.agents), 0)
        e.learn.observe("q4", "pon el bombo más fuerte?", SESS, {"mensaje": "x", "cambios": {"pistas": [{"id": "d1", "codigo": "x"}]}}, "es", ts=NOW - 5 * DAY)
        self.assertEqual(e.learn.refresh_cache(e.agents), 0)                                         # una orden, no una pregunta de enseñanza


if __name__ == "__main__":
    unittest.main()
