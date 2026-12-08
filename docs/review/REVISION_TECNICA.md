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

### I-01 · High · The SuperCollider DMG is not pinned

The [macOS packaging script](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/packaging/macos/build.sh#L49-L63) selects a DMG from the latest release on a clean build and mounts it after downloading, without checking an expected hash in that code path. Builds from the same commit on different dates could package different SuperCollider versions. A published installer does not establish that the next build is reproducible.

**Proposal:** Pin the version, compatible asset name, and expected SHA-256. Update the three together in a reviewable change.

**Acceptance:** Two clean builds from the same commit select the same DMG. An incorrect hash stops packaging before the DMG is mounted.

### M-03 · Medium · The validated tempo can differ from the applied tempo

The [local route](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/gateway.py#L91-L151) rounds the BPM when matching it against the input, then truncates it when passing it to the tempo action. [PR #155](https://github.com/vsalesa/tidal-studio/pull/155) has merged and fixed the unsolicited “120 BPM” response. This is a separate remaining case, not a reason to reopen that PR.

**Proposal:** Validate and apply the same BPM value. As long as the action requires an integer, reject fractional model output on the local route rather than reinterpreting it.

**Acceptance:** With a stub model, a valid integer BPM is applied exactly, a fractional value does not change tempo through this route, and tempo locks and the deterministic route still behave as before.

## Maintenance

- Review the current `main` on each pass, even if this documentation branch does not advance alongside the code.
- Mark a finding resolved only with verifiable evidence. Link open PRs and state their status without treating them as shipped.
- Prioritize new findings and material status changes. Do not log unchanged checks again.
