# Voice Clone QC Reference

Use this reference when judging whether a reference-voice narration workflow is mature enough for repeatable production.

## Production Gates

### Rights and Scope

- Confirm the speaker owns the voice or has explicitly approved this use.
- Record allowed use, expiration, client/project, and publish surface in the project manifest.
- Keep raw reference voice and consent records out of git unless publication rights are explicit.
- Do not publish impersonation-style outputs without clear user and speaker authorization.

### Reference Audio

- Prefer 10-30 seconds of clean speech per reference clip. Use multiple clips only when each one is clean and accurately transcribed.
- Use mono WAV for local processing. Keep sample rate at 24 kHz or higher.
- Reject clips with music, overlapping voices, heavy room reverb, clipping, aggressive compression, or mismatched language/style.
- Store exact reference text and check that the clip says only that text.

### Script and Prosody

- Keep each segment independently regenerable.
- Record `role`, `text`, `speed`, `break_after_ms`, and `char_count` for every segment.
- Keep short-video Chinese narration near the target duration by revising segments and local speed first.
- Treat global time scaling outside `0.85-1.15` as a release blocker unless the user explicitly accepts the synthetic sound.

### Audio QC

- Target final delivery loudness around `-16 LUFS` for short video, with true peak at or below `-1.5 dBTP`.
- A practical `ffmpeg volumedetect` proxy is mean volume between about `-24 dB` and `-12 dB`, with max volume no higher than about `-1 dB`.
- Listen for metallic artifacts, swallowed consonants, unstable pitch, unnatural breath cuts, and over-compressed pauses after any time scaling.

### Transcript QC

- Transcribe the final narration.
- Fail the render if forbidden reference-only terms appear.
- Compare transcript to the target script after punctuation removal. Investigate low match ratios, especially around names, numbers, product terms, and calls to action.
- Keep a reviewed transcript under `validation/`.

### Speaker Similarity QC

- Use a human scorecard at minimum: similarity, stability, pronunciation, emotion, and naturalness, each on a 1-5 scale.
- When embedding tooling is available, compare generated speech to the approved reference set with ECAPA, WavLM, pyannote, or an equivalent speaker verification model.
- Do not tune only for embedding similarity; reject outputs that sound similar but distort the script or emotion.

### Reproducibility

- Record engine, model, checkpoint, device, inference steps, seed, reference audio, reference text, segment plan, post-processing filters, and final media paths.
- Keep absolute local paths in private logs only. Published logs should use relative paths or manifest aliases.
- Save a QC report for every accepted render.

## Maturity Rubric

| Area | Prototype | Production-Ready |
|---|---|---|
| Rights | User says it is okay | Manifest records ownership or explicit consent |
| Reference | Any audible clip | Clean mono clip, exact transcript, no background overlap |
| Leakage | Human spot check | Forbidden terms plus ASR/script similarity gate |
| Timing | Global stretch after render | Segment-level pacing with minimal global scaling |
| Audio | Sounds acceptable once | Loudness, clipping, duration, and listen-through checks |
| Similarity | Subjective impression | Human scorecard plus optional embedding comparison |
| Reproducibility | Local scratch files | Plan, log, transcript, QC report, and manifest |

## Useful Commands

Run the repository QC pass:

```bash
python3 scripts/qc_voice_clone_project.py \
  --report validation/openview_intro_voice_v3_qc_report.md
```

Run strict fail-level gating:

```bash
python3 scripts/qc_voice_clone_project.py --strict
```

Inspect media manually:

```bash
ffprobe -v error -show_format -show_streams -of json renders/openview_intro_voice_v3.m4a
ffmpeg -hide_banner -nostats -i renders/openview_intro_voice_v3.m4a -af volumedetect -f null -
```
