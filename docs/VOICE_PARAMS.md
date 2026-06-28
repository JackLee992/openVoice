# Current Voice Parameters

This file records the packaged OpenView narration setup.

## Engine

- TTS engine: F5-TTS
- Model: `F5TTS_v1_Base`
- Device used locally: `mps`
- Inference steps: `nfe_step=16`
- Silence removal during segment generation: enabled

## Reference Strategy

The workflow prefers a clean bootstrap reference sample generated from target-style wording. This reduces leakage from the original source clip and makes the final narration easier to validate against the intended script.

Raw reference files are intentionally not committed. Keep them under ignored local folders such as `assets/` or `tmp/`.

## SSML-Style Prosody Plan

The executable plan for the packaged sample is `openview_script_ssml_v3.json`.

F5-TTS does not directly parse `<speak>` tags, so the plan is implemented as renderable parameters:

- `speed`: passed to F5 for each speech group.
- `break_after_ms`: inserted as real silence after that speech group.
- `role`: labels the storytelling function of the group.

Current OpenView speed profile:

- Main narration: `1.25`
- Closing CTA: `1.1`

## Timing

- Final target duration: `58-74s`
- Rendered duration: about `61.2s`
- Global scale factor recorded in `openview_render_log_v3.json`: `1.0`
- Final accepted audio: `renders/openview_intro_voice_v3.m4a`

## Post Processing

The final narration uses light delivery post-processing:

- High-pass: `75Hz`
- Low-pass: `8200Hz`
- Loudness target: around `-16 LUFS`
- Practical peak ceiling: about `-1.5 dB`

## Leakage Check

The generated narration was transcribed and checked for source-only terms. Reviewed transcript:

- `validation/openview_intro_voice_v3_transcript.txt`

## Expanded QC

Run the repository QC script after each render:

```bash
python3 scripts/qc_voice_clone_project.py \
  --report validation/openview_intro_voice_v3_qc_report.md
```

The script checks plan structure, forbidden-term leakage, script/transcript similarity, media metadata, loudness proxy metrics, timing, portability, and reproducibility gaps. Use `--strict` when deciding whether a render has fail-level issues.
