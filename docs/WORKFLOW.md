# openVoice Workflow

1. Confirm the reference voice is owned or explicitly authorized for this output.
2. Keep raw voice assets, consent records, failed takes, and model scratch files in ignored local folders.
3. Start each project from `templates/voice_clone_project_manifest.json` so model settings, rights, reference assets, target duration, outputs, and QC evidence stay traceable.
4. Extract or prepare a clean reference segment from the approved speaker.
5. Verify the reference segment: mono WAV, no music, no overlap, no clipping, accurate reference text, and the same language/style as the target read.
6. Generate a short clean bootstrap sample from target-script wording when direct source reference causes word leakage.
7. Use the bootstrap sample as the F5 reference to reduce source-script word leakage.
8. Render each SSML-style plan segment with its own `speed`.
9. Insert `break_after_ms` as real silence.
10. Tune segment wording, speed, and pauses toward the target duration before any global time-scaling.
11. Treat global time scaling outside `0.85-1.15` as a release blocker unless the user explicitly accepts a more synthetic sound.
12. Transcribe the generated narration and reject any render with source-only terms.
13. Compare the transcript against the target script and review names, numbers, brand terms, and calls to action.
14. Run loudness and media QC with `scripts/qc_voice_clone_project.py`.
15. Publish only the approved final audio, transcript, render log, and QC report.
