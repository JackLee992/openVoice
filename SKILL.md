---
name: openvoice
description: Build and QA Chinese reference-voice short-video narration with consenting voice cloning, F5-TTS, SSML-style prosody plans, anti-leakage bootstrap references, transcript validation, timing checks, loudness checks, and reusable audio samples. Use when asked to clone or tune a consenting reference voice, generate Chinese voice-over audio, render OpenView/product-intro narration, diagnose voice-clone quality gaps, or package a reproducible voice-clone workflow.
---

# openVoice

## Safety Boundary

Use this workflow only with a voice the user owns or has explicit permission to use. Keep raw reference audio, consent records, failed takes, and speaker-similarity reports local unless the user explicitly asks to publish them and has rights to do so.

Do not use this skill to impersonate a real person without permission, bypass attribution, or publish a clone that the speaker did not approve.

## Required Inputs

- A target script or `*_script_ssml_*.json` plan with `segments[].text`, `speed`, `break_after_ms`, `role`, and `index`.
- One or more clean reference clips plus exact reference text. Prefer 10-30 seconds per clip, dry speech, no background music, no overlapping voices, and the same language/style as the target read.
- A project manifest based on `templates/voice_clone_project_manifest.json` for model settings, rights notes, source paths, target duration, outputs, and QC evidence.
- A forbidden-term list when the reference source contains words that must not leak into the generated read.

## Workflow

1. Confirm rights and keep raw voice assets under ignored local folders such as `assets/` or `tmp/`.
2. Normalize reference clips to mono WAV, remove leading/trailing silence, and verify the reference text exactly matches the spoken words.
3. If direct reference audio causes source-word leakage, generate a short bootstrap reference from clean target-script wording and use that as the final F5 reference.
4. Create or revise the SSML-style JSON plan. Keep each segment short enough to regenerate independently, and tune `speed` plus `break_after_ms` before applying any global time scaling.
5. Render segment audio with recorded model settings: engine, model, device, inference steps, seed if available, reference audio, reference text, and post-processing filters.
6. Concatenate segments with real silence for `break_after_ms`.
7. Avoid large global time scaling. Treat `0.85-1.15` as the preferred range; if the required scale falls outside that range, rewrite the plan or regenerate segments closer to target timing.
8. Transcribe the generated narration and reject output that contains forbidden reference terms or materially changes the target script.
9. Run media QC:

```bash
python3 scripts/qc_voice_clone_project.py \
  --report validation/openview_intro_voice_v3_qc_report.md
```

Use `--strict` when deciding whether a render has fail-level issues:

```bash
python3 scripts/qc_voice_clone_project.py --strict
```

10. Publish only the final audio, transcript, render log, and QC report that the user has approved.

## Included Example

This repository includes the reviewed OpenView narration sample:

- Plan: `openview_script_ssml_v3.json`
- Render log: `openview_render_log_v3.json`
- Audio: `renders/openview_intro_voice_v3.m4a`
- Transcript: `validation/openview_intro_voice_v3_transcript.txt`
- QC report: `validation/openview_intro_voice_v3_qc_report.md`

It also includes a short bootstrap reference sample at `renders/samples/openvoice_bootstrap_sample.m4a` with matching evidence under `validation/samples/`.

## Resources

- Read `references/voice-clone-qc.md` for the maturity rubric and acceptance gates.
- Use `templates/voice_clone_project_manifest.json` when starting a new voice-clone project.
- Use `docs/WORKFLOW.md` for the compact production sequence.
- Use `docs/VOICE_PARAMS.md` for the current OpenView settings and known limitations.
- Use `scripts/qc_voice_clone_project.py` for deterministic transcript, timing, loudness, and reproducibility checks.

## Reporting

When reporting a completed render, include the audio path, target duration, actual duration, scale factor, model settings, reference strategy, transcript leakage result, loudness result, and any remaining QC warnings.
