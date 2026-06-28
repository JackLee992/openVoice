# Voice Clone QC Report

Verdict: `WARN`

## Metrics

- `audio_channels`: `1`
- `audio_duration_seconds`: `61.2`
- `audio_sample_rate`: `48000`
- `finding_summary`: `{'fail': 0, 'warn': 3, 'pass': 1, 'info': 1}`
- `forbidden_terms_found`: `[]`
- `max_volume_db`: `-1.4`
- `mean_volume_db`: `-17.6`
- `planned_char_count`: `333`
- `scale_factor`: `1.0`
- `script_transcript_match_ratio`: `0.9429`
- `segment_count`: `13`
- `target_duration_seconds`: `58-74`
- `video_duration_seconds`: `None`

## Findings

| Severity | Area | Message |
|---|---|---|
| warn | reference | Reference audio is local-only or not machine-verifiable in the plan |
| pass | transcript | No forbidden reference terms found in transcript |
| warn | reproducibility | No filled project manifest found; use templates/voice_clone_project_manifest.json |
| warn | rights | No rights/consent note found in the repository or validation folder |
| info | speaker_similarity | No embedding-based speaker similarity check is bundled; add local ECAPA/WavLM/pyannote review when available |
