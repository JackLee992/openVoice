# openVoice

`openVoice` is a reusable Codex skill and repository for generating Chinese short-video narration with a consenting reference voice, F5-TTS, SSML-style prosody plans, and deterministic QC gates.

The first packaged sample is the approved OpenView intro audio in the “李叨叨爆品狠招”口播风格. The raw reference voice and consent material are intentionally kept outside git; this repository stores the reproducible plan, render metadata, transcript, final audio, and QC evidence.

## What It Does

- Creates SSML-style JSON plans for short-video narration.
- Uses clean bootstrap reference audio to reduce source-word leakage.
- Records model settings, reference strategy, segment timing, and post-processing.
- Checks transcript/script similarity, forbidden-term leakage, audio metadata, loudness proxy metrics, timing, and reproducibility gaps.
- Packages the workflow as a local Codex skill named `$openvoice`.

## Included Outputs

- Audio: `renders/openview_intro_voice_v3.m4a`
- SSML-style plan: `openview_script_ssml_v3.json`
- Render log: `openview_render_log_v3.json`
- Transcript: `validation/openview_intro_voice_v3_transcript.txt`
- QC report: `validation/openview_intro_voice_v3_qc_report.md`
- Bootstrap sample audio: `renders/samples/openvoice_bootstrap_sample.m4a`
- Bootstrap sample evidence: `validation/samples/`

## Validation

Run the default OpenView QC pass:

```bash
python3 scripts/qc_voice_clone_project.py \
  --report validation/openview_intro_voice_v3_qc_report.md
```

Run fail-level release gating:

```bash
python3 scripts/qc_voice_clone_project.py --strict
```

Inspect the packaged audio:

```bash
ffprobe -v error \
  -show_entries format=duration,size,bit_rate:stream=codec_name,sample_rate,channels \
  -of json renders/openview_intro_voice_v3.m4a
```

## Current Example Settings

- Engine: F5-TTS
- Model: `F5TTS_v1_Base`
- Device used locally: `mps`
- Inference steps: `nfe_step=16`
- Global time scale: `1.0`
- Target duration window: `58-74s`
- Final audio duration: about `61.2s`
- Main narration speed: `1.25`
- Closing CTA speed: `1.1`

## Reproduction Notes

Use `templates/voice_clone_project_manifest.json` for every new voice project. Keep raw reference audio, consent notes, failed generations, and speaker-similarity reports in ignored local folders such as `assets/` or `tmp/`.

The bundled QC script can verify deterministic project evidence, but it does not replace human listening review or embedding-based speaker similarity checks. A release-ready clone should still be reviewed for similarity, stability, pronunciation, emotion, and naturalness.
