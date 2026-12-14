# Tidal Studio technical review

This review log records evidence, proposed changes, and acceptance criteria. It does not implement changes. Code links are pinned to the reviewed commit so the evidence remains reproducible as `main` moves forward.

## 2026-12-08 · Maestro, local-model coverage, and the macOS installer

**Baseline:** [`main` · `2ae1e05`](https://github.com/vsalesa/tidal-studio/commit/2ae1e05d5a085abb97055436373c0d79050525a2), containing v0.36.4. This was a static review. No models, installers, or regression tests were run for these findings.

### M-01 · High · The benchmark can pass with zero local coverage

[The benchmark](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/tools/intent_bench.py#L36-L75) reports 100% precision when it executes no commands. Its exit condition checks neither execution count nor coverage. If the model starts but abstains on every case, the benchmark can report 0% coverage and 100% precision and still pass. This follows from the code; it is not a measurement of the current model. The benchmark measures the local-model gateway, not the deterministic parser or the full workflow.

**Proposal:** Report precision as not measurable when nothing executes. Fail on total abstention and keep the requirement of zero incorrect executions. Measure the current baseline before setting a higher minimum coverage threshold.

**Acceptance:** With a stub model, total abstention fails, an incorrect execution fails, and a correct execution on an expected command yields the expected precision and coverage. No paid inference is needed.

### M-02 · High · Moving on counts as accepting a specialist response

[Chat routing](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/app.py#L984-L1005) and [acceptance recording](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/agentquality.py#L92-L101) show that if the next message is not attributed to a complaint, Maestro tries to mark the most recent pending specialist response as accepted without filtering by song or session. [The monitor](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/agentquality.py#L177-L230) counts that as acceptance. Changing subjects or songs can therefore distort comparisons between model backends.

**Proposal:** Keep “no feedback” separate from acceptance. Tie explicit feedback to the response ID and its song and session.

**Acceptance:** Opening another song or making an unrelated request does not record an acceptance. Choosing an option counts only for the selected response and cannot be counted twice.

**2026-12-12 · New consequence, not a separate finding.** [PR #178](https://github.com/vsalesa/tidal-studio/pull/178) lowered the default in-app local-trial threshold from ten to five consecutive successes and the [export's high-acceptance threshold](https://github.com/vsalesa/tidal-studio/blob/e7ab1189e0129c4811d46b959bcda42edd677c30/server/aiexport.py#L153-L183) to five responses and three positive signals. I ran the pinned Python summarizer with five schema-valid Claude events, three implicit accepts and two unanswered. It emitted a local candidate with 100% acceptance (3 positive / 3 signals; coverage 3/5). An otherwise identical no-feedback fixture did not qualify. This is a label on a synthetic export, not an observed role switch. Keep those classifications separate, expose feedback coverage and provenance, and test that unrelated-song/implicit events cannot qualify as deliberate approval.

### I-01 · High · The SuperCollider DMG is not pinned

The [macOS packaging script](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/packaging/macos/build.sh#L49-L63) selects a DMG from the latest release on a clean build and mounts it after downloading, without checking an expected hash in that code path. Builds from the same commit on different dates could package different SuperCollider versions. A published installer does not establish that the next build is reproducible.

**Proposal:** Pin the version, compatible asset name, and expected SHA-256. Update the three together in a reviewable change.

**Acceptance:** Two clean builds from the same commit select the same DMG. An incorrect hash stops packaging before the DMG is mounted.

### M-03 · Medium · The validated tempo can differ from the applied tempo

The [local route](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/gateway.py#L91-L151) rounds the BPM when matching it against the input, then truncates it when passing it to the tempo action. [PR #155](https://github.com/vsalesa/tidal-studio/pull/155) has merged and fixed the unsolicited “120 BPM” response. This is a separate remaining case, not a reason to reopen that PR.

**Proposal:** Validate and apply the same BPM value. As long as the action requires an integer, reject fractional model output on the local route rather than reinterpreting it.

**Acceptance:** With a stub model, a valid integer BPM is applied exactly, a fractional value does not change tempo through this route, and tempo locks and the deterministic route still behave as before.

## 2026-12-09 · WAV export length and Agent Network labels

**Baseline:** [`main` · `5d1ac1c`](https://github.com/vsalesa/tidal-studio/commit/5d1ac1c379d8e8639f37f969e5868a5151945f5b), v0.36.8. Source review only: no audio was rendered and no model provider was called.

### E-01 · High · “Full song” can select a partial WAV export

[The backend](https://github.com/vsalesa/tidal-studio/blob/5d1ac1c379d8e8639f37f969e5868a5151945f5b/server/exportrender.py#L238-L252) reports the combined track period and whether it is over the limit. [The WAV dialog](https://github.com/vsalesa/tidal-studio/blob/5d1ac1c379d8e8639f37f969e5868a5151945f5b/web/app.js#L3964-L3995) displays a warning but still clamps “Full song” and “Full ×2” to 999 cycles. For example, detected periods of 31 and 37 cycles give a combined period of 1,147; the “Full song” button selects 999. With a 600-cycle arrangement, one pass fits but “Full ×2” also selects 999 rather than 1,200. The export can therefore stop short of what the selected preset promises.

**Proposal:** Disable each full-length preset independently when its length exceeds the limit, while leaving manual length available. If period analysis excludes a track or returns a track error, label the result as partial or unknown rather than exact. See the [length job and per-track results](https://github.com/vsalesa/tidal-studio/blob/5d1ac1c379d8e8639f37f969e5868a5151945f5b/server/exportrender.py#L377-L401).

**Acceptance:** A stubbed 1,147-cycle report disables both full presets; 999 allows one exact pass; 600 allows one pass but not two. A missing or failed period is never presented as an exact full-song length. Manual export of 999 cycles remains possible.

### M-04 · Medium · Agent Network can show the wrong remote model

[The Network tab](https://github.com/vsalesa/tidal-studio/blob/5d1ac1c379d8e8639f37f969e5868a5151945f5b/web/agents.js#L90-L107) skips an unavailable local model but renders the next engine alias using [a fixed display map](https://github.com/vsalesa/tidal-studio/blob/5d1ac1c379d8e8639f37f969e5868a5151945f5b/web/agents.js#L7-L15). A `local → haiku` specialist can therefore show “Claude Haiku” when local is off and the configured provider is OpenAI-compatible. [Backend resolution](https://github.com/vsalesa/tidal-studio/blob/5d1ac1c379d8e8639f37f969e5868a5151945f5b/server/agents.py#L282-L320) applies Claude aliases only to Anthropic or Claude Code; the [OpenAI-compatible path](https://github.com/vsalesa/tidal-studio/blob/5d1ac1c379d8e8639f37f969e5868a5151945f5b/server/llm.py#L182-L196) sends the configured model ID. That makes the card unreliable for comparing local and remote routing. It is not evidence that any actual request was billed.

**Proposal:** Expose the provider and model ID resolved by the backend, without exposing credentials. Distinguish the configured fallback from the engine that actually handled a request, which belongs in the request trace. Keep route ordering and guards unchanged.

**Acceptance:** With local off and an OpenAI-compatible stub configured with a non-Claude model, the displayed fallback matches the model ID sent to the stub. Anthropic and Claude Code labels remain correct, and a request that falls through uses its actual engine in the trace.

## 2026-12-10 · WAV export fade in PR #173

**Baseline:** [PR #173](https://github.com/vsalesa/tidal-studio/pull/173), open at review time, head `c0a2704`. Source review and gain calculation only; no live render or listening test.

### W-03 · High · Default Automatic fades musical content, not just the tail

**Status (2026-12-11): addressed in merged [PR #173](https://github.com/vsalesa/tidal-studio/pull/173), tagged v0.37.0.** [Merged backend](https://github.com/vsalesa/tidal-studio/blob/d80a240ec632309d6868fd190ee936aec59e68d2/server/exportrender.py#L325-L347) caps Automatic at the actual post-song tail. The [synthetic regression](https://github.com/vsalesa/tidal-studio/blob/d80a240ec632309d6868fd190ee936aec59e68d2/tests/test_export.py#L375-L415) checks a marker just before the 32-cycle boundary. This status is based on merged code and the regression present in source; no native WAV listening test was run for this review.

[The backend](https://github.com/vsalesa/tidal-studio/blob/c0a270435cd341e400529377a6237c70726951e9/server/exportrender.py) computes Automatic from the duration of the selected cycles, then applies the cosine fade to the **end of the rendered file**. For 32 cycles at 120 BPM (64 s at four beats per cycle) and the minimum 1.5 s dry tail, the 8 s fade starts 6.5 s before the musical boundary. At that boundary the gain is about 0.084 (−21.5 dB). The file still contains the ending, but the default can make it sound cut off, undermining the intent of isolated full-song export.

**Proposal:** Keep Automatic as the default only if it fades the actual post-song tail. Otherwise default to No fade and leave fades that overlap the music as an explicit choice.

**Acceptance:** Render a dry test with a distinctive transient just before the last cycle boundary. Compare default versus No fade from the same raw render: samples before the musical boundary should be unchanged with the recommended default, while an explicit overlapping fade should still attenuate the marker.

### W-04 · Medium · Fade preview can disagree with the applied result

**Status (2026-12-11): addressed for the Automatic fallback.** The [merged dialog](https://github.com/vsalesa/tidal-studio/blob/d80a240ec632309d6868fd190ee936aec59e68d2/web/app.js#L3970-L3990) labels Automatic as an estimate; [completion](https://github.com/vsalesa/tidal-studio/blob/d80a240ec632309d6868fd190ee936aec59e68d2/web/app.js#L4054-L4061) reports the actual applied fade when nonzero. The Custom preview still uses project tempo and the minimum tail; it does not claim a resolved render duration.

[The dialog](https://github.com/vsalesa/tidal-studio/blob/c0a270435cd341e400529377a6237c70726951e9/web/app.js) estimates fade using project tempo and the minimum tail. The backend uses effective render CPS and actual WAV length. Four cycles at project tempo 120 BPM preview a 2.0 s Automatic fade; at an effective override of 60 BPM, the same four cycles yield a 2.4 s backend fade. Effect tails can also change the plotted start relative to the file end.

**Acceptance:** Exercise a tempo override and a long effect tail. Use resolved render parameters for the preview where available; otherwise label it as estimated and show the actual applied fade with the result.

## 2026-12-11 · Manual cycle count can be replaced during WAV export

**Baseline:** [`main` · `d80a240`](https://github.com/vsalesa/tidal-studio/commit/d80a240ec632309d6868fd190ee936aec59e68d2), the v0.37.0 tag. Reproduced by running the exact browser handlers with a stub DOM and a delayed length response. No browser audio or render was run.

### W-05 · High · A late length result overrides an explicit export length

While the export dialog is still analyzing length, the user can type a cycle count or select **1 cycle**. When the [status handler](https://github.com/vsalesa/tidal-studio/blob/d80a240ec632309d6868fd190ee936aec59e68d2/web/app.js#L3999-L4022) receives a valid count greater than one, `applyFull` replaces the input unconditionally. The [Export handler and request](https://github.com/vsalesa/tidal-studio/blob/d80a240ec632309d6868fd190ee936aec59e68d2/web/app.js#L4004-L4044) use the overwritten value. In the harness, both typing **4** and clicking **1 cycle** were replaced by **32**, and the outgoing request contained `cycles: 32`. At 120 BPM, that turns an intended 8-second musical render into 64 seconds, excluding tails. This is separate from the 999-cycle cap in E-01.

**Proposal:** Track whether the selection is untouched, explicit (typed or **1 cycle**), or derived (**Full song**/**Full ×2**). Late analysis can refresh the length label and an untouched or explicitly derived selection, but must not overwrite an explicit count. Keep the existing over-limit decision separate.

**Acceptance:** Delay the analysis response to 32 cycles. Type 4 or choose 1 before it returns; check the input, duration/fade preview, and `/api/export/start` payload all preserve the explicit choice. Without input, the suggested count may update to 32. For **Full song**/**Full ×2**, update only the derived selection and never silently clamp it. Canceling or starting export must still prevent a late update.

## 2026-12-12 · Exact volume command changes gain on non-volume requests

### M-04 · High · The exact volume route can propose a gain change the user did not ask for

[PR #178](https://github.com/vsalesa/tidal-studio/pull/178) is on `main` at [`e7ab118`](https://github.com/vsalesa/tidal-studio/commit/e7ab1189e0129c4811d46b959bcda42edd677c30); the packaging version there remains 0.38.1. The [gateway](https://github.com/vsalesa/tidal-studio/blob/e7ab1189e0129c4811d46b959bcda42edd677c30/server/gateway.py#L132-L141) takes the [exact-command result](https://github.com/vsalesa/tidal-studio/blob/e7ab1189e0129c4811d46b959bcda42edd677c30/server/router.py#L165-L177) before attempting the local model. [Volume parsing](https://github.com/vsalesa/tidal-studio/blob/e7ab1189e0129c4811d46b959bcda42edd677c30/server/volume.py#L15-L84) recognizes a direction but neither rejects an explicit negation nor requires the remaining tokens to describe volume. Track resolution allows the highest score instead of checking that all named targets refer to the same track.

I verified connector blob hashes and ran the unmodified Python router and the five existing volume tests against synthetic tracks; those five tests pass. The following added cases call the original `router.exact_command`. They inspect the proposed track-code payload; no live session, model or audio was run.

| Input | Expected gain effect | Observed exact-command payload |
| --- | --- | --- |
| `do not increase volume of Kick` | None | Kick 1.00 → 1.30 |
| `raise pitch of Kick` | None | Kick 1.00 → 1.30 |
| `sube la octava de las trompetas` | None | Trompeta 0.80 → 1.04 |
| `sube el volumen de d1 kick` (d1 is Trompeta, Kick is d2) | None until the target is clear | d1 0.80 → 1.04 |
| `sube el volumen de las trompetas` | Trompeta 0.80 → 1.04 | Trompeta 0.80 → 1.04 (positive control) |

**Proposal:** Keep the fast path for affirmative, supported volume phrases with one unambiguous target. Reject negated, non-volume or mixed requests and conflicting ID/name matches before constructing a mutation. A decline must not permit a fallback path to change gain in response to an explicit no-change instruction. Keep lock checks, pattern gain handling, caps and undo.

**Acceptance:** Add the five cases above to a Python regression test, asserting exact changed track and gain for the positive case and no gain payload for the others. Then exercise the original chat boundary with no model, the local model and remote fallback: no case above should save a gain change except the affirmative command. With a locked track, pattern gain and a track at its gain limit, preserve the current decline/message behavior. Undo should restore the affirmative edit exactly. This review changed no production code.

## 2026-12-14 · Release publishing does not consume the CodeQL result

### S-01 · Medium · PR #175 adds a Security failure, not a release gate

[PR #175](https://github.com/vsalesa/tidal-studio/pull/175) is open. At [its reviewed head](https://github.com/vsalesa/tidal-studio/blob/22e26dd48faa6a4549b2c3886e055ca614e69a4e/.github/workflows/security.yml#L121-L150), the new zero-open-CodeQL check runs in the export job, which is intentionally skipped on pull requests. The proposed release checklist makes reading a green main run a manual preflight. This is useful, but it does not bind publication to the scan result for the release commit.

On [current main](https://github.com/vsalesa/tidal-studio/commit/af165f5fe31d53e940f74a3e33e65cdf013a7298), the independently triggered [Installers workflow](https://github.com/vsalesa/tidal-studio/blob/af165f5fe31d53e940f74a3e33e65cdf013a7298/.github/workflows/installers.yml#L12-L29) can publish from main, a version tag, or explicit dispatch. Its [publishing job](https://github.com/vsalesa/tidal-studio/blob/af165f5fe31d53e940f74a3e33e65cdf013a7298/.github/workflows/installers.yml#L342-L377) depends on the reuse/build jobs, not on Security. The [latest observed main Security run](https://github.com/vsalesa/tidal-studio/actions/runs/49264553509) was green; source review does not establish that an unsafe release occurred.

**Proposal:** Keep installers building independently. Gate only the publishing job on a successful, completed CodeQL result for the exact release SHA and an explicit zero-open-alert summary, or label #175 as a manual preflight only. Do not equate an absent summary with zero alerts.

**Acceptance:** In a controlled CI check with fixture statuses, verify that a missing, pending, failed, or different-SHA scan prevents publishing, while an exact-SHA completed scan with zero CodeQL alerts permits publication. Scorecard-only alerts should remain informational. Builds for PRs should still run independently.

## Maintenance

- Review the current `main` on each pass, even if this documentation branch does not advance alongside the code.
- Mark a finding resolved only with verifiable evidence. Link open PRs and state their status without treating them as shipped.
- Prioritize new findings and material status changes. Do not log unchanged checks again.
