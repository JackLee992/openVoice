#!/usr/bin/env python3
"""QC a reference-voice narration project.

The script intentionally avoids heavy ML dependencies. It checks the pieces that
should be deterministic in every environment, then points to optional speaker
similarity review for the parts that require local models or human listening.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, asdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


DEFAULT_PLAN = "openview_script_ssml_v3.json"
DEFAULT_RENDER_LOG = "openview_render_log_v3.json"
DEFAULT_TRANSCRIPT = "validation/openview_intro_voice_v3_transcript.txt"
DEFAULT_AUDIO = "renders/openview_intro_voice_v3.m4a"
DEFAULT_VIDEO = ""


@dataclass
class Finding:
    severity: str
    area: str
    message: str


def add(findings: List[Finding], severity: str, area: str, message: str) -> None:
    findings.append(Finding(severity=severity, area=area, message=message))


def read_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def text_units(text: str) -> str:
    """Keep CJK characters plus ASCII letters/digits for fuzzy script matching."""
    return "".join(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fffA-Za-z0-9]", text))


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fffA-Za-z0-9]", text))


def parse_target_duration(value: Any) -> Optional[Tuple[float, float]]:
    if isinstance(value, (int, float)):
        numeric = float(value)
        return numeric, numeric
    if isinstance(value, str):
        match = re.match(r"^\s*(\d+(?:\.\d+)?)\s*[-~]\s*(\d+(?:\.\d+)?)\s*$", value)
        if match:
            return float(match.group(1)), float(match.group(2))
        single = re.match(r"^\s*(\d+(?:\.\d+)?)\s*$", value)
        if single:
            numeric = float(single.group(1))
            return numeric, numeric
    return None


def run_json_command(command: List[str]) -> Optional[Dict[str, Any]]:
    try:
        proc = subprocess.run(command, check=True, text=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def probe_media(path: Path) -> Optional[Dict[str, Any]]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or not path.exists() or path.is_dir():
        return None
    return run_json_command(
        [
            ffprobe,
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ]
    )


def run_volumedetect(path: Path) -> Dict[str, Optional[float]]:
    ffmpeg = shutil.which("ffmpeg")
    result: Dict[str, Optional[float]] = {"mean_volume_db": None, "max_volume_db": None}
    if not ffmpeg or not path.exists() or path.is_dir():
        return result
    proc = subprocess.run(
        [ffmpeg, "-hide_banner", "-nostats", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
        text=True,
        capture_output=True,
    )
    output = proc.stderr + proc.stdout
    mean_match = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?) dB", output)
    max_match = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?) dB", output)
    if mean_match:
        result["mean_volume_db"] = float(mean_match.group(1))
    if max_match:
        result["max_volume_db"] = float(max_match.group(1))
    return result


def media_duration(probe: Optional[Dict[str, Any]]) -> Optional[float]:
    if not probe:
        return None
    try:
        return float(probe.get("format", {}).get("duration"))
    except (TypeError, ValueError):
        return None


def streams_of_type(probe: Optional[Dict[str, Any]], codec_type: str) -> List[Dict[str, Any]]:
    if not probe:
        return []
    return [stream for stream in probe.get("streams", []) if stream.get("codec_type") == codec_type]


def check_plan(plan: Dict[str, Any], findings: List[Finding], metrics: Dict[str, Any]) -> None:
    required = ["version", "target_duration_seconds", "segments", "forbidden_reference_terms"]
    for key in required:
        if key not in plan:
            add(findings, "fail", "plan", f"Missing required key: {key}")

    segments = plan.get("segments") or []
    metrics["segment_count"] = len(segments)
    metrics["planned_char_count"] = sum(cjk_count(str(seg.get("text", ""))) for seg in segments)
    metrics["target_duration_seconds"] = plan.get("target_duration_seconds")

    if not isinstance(segments, list) or not segments:
        add(findings, "fail", "plan", "No renderable segments found")
        return

    for expected_index, segment in enumerate(segments, start=1):
        index = segment.get("index")
        text = str(segment.get("text", ""))
        speed = segment.get("speed")
        pause = segment.get("break_after_ms")
        recorded_chars = segment.get("char_count")
        counted_chars = cjk_count(text)

        if index != expected_index:
            add(findings, "fail", "plan", f"Segment index {index} should be {expected_index}")
        if not text.strip():
            add(findings, "fail", "plan", f"Segment {expected_index} has empty text")
        if not isinstance(speed, (int, float)):
            add(findings, "fail", "plan", f"Segment {expected_index} has non-numeric speed")
        elif not 0.65 <= float(speed) <= 1.25:
            add(findings, "warn", "prosody", f"Segment {expected_index} speed {speed} is outside the broad safe range 0.65-1.25")
        if not isinstance(pause, (int, float)):
            add(findings, "fail", "plan", f"Segment {expected_index} has non-numeric break_after_ms")
        elif not 0 <= float(pause) <= 1200:
            add(findings, "warn", "prosody", f"Segment {expected_index} pause {pause}ms is unusual for short-video narration")
        if isinstance(recorded_chars, int) and recorded_chars != counted_chars:
            add(
                findings,
                "warn",
                "plan",
                f"Segment {expected_index} char_count is {recorded_chars}, counted {counted_chars}",
            )

    reference_audio = str(plan.get("reference_audio", ""))
    reference_text = str(plan.get("reference_text", ""))
    if "local-only" in reference_audio or not reference_audio:
        add(findings, "warn", "reference", "Reference audio is local-only or not machine-verifiable in the plan")
    if "local-only" in reference_text or not reference_text:
        add(findings, "warn", "reference", "Reference text is local-only or not machine-verifiable in the plan")


def check_render_log(render_log: Dict[str, Any], findings: List[Finding], metrics: Dict[str, Any]) -> None:
    scale_factor = render_log.get("scale_factor")
    metrics["scale_factor"] = scale_factor
    if isinstance(scale_factor, (int, float)):
        scale = float(scale_factor)
        if scale < 0.75 or scale > 1.25:
            add(
                findings,
                "fail",
                "timing",
                f"Global time scale {scale:.3f} is far outside the production range; regenerate closer to target timing",
            )
        elif scale < 0.85 or scale > 1.15:
            add(findings, "warn", "timing", f"Global time scale {scale:.3f} is outside the preferred 0.85-1.15 range")
    else:
        add(findings, "warn", "timing", "Render log has no numeric scale_factor")

    source_log = str(render_log.get("source_log", ""))
    if source_log and os.path.isabs(source_log):
        add(findings, "warn", "portability", "Render log source_log is an absolute local path")

    previous_next = -math.inf
    for segment in render_log.get("segments", []) or []:
        start = segment.get("target_start_seconds")
        next_start = segment.get("target_next_start_seconds")
        if isinstance(start, (int, float)) and start < previous_next - 0.02:
            add(findings, "fail", "timing", f"Segment {segment.get('index')} target timing overlaps previous segment")
        if isinstance(next_start, (int, float)):
            previous_next = float(next_start)


def check_transcript(plan: Dict[str, Any], transcript: str, findings: List[Finding], metrics: Dict[str, Any]) -> None:
    forbidden = [str(term) for term in plan.get("forbidden_reference_terms", []) if str(term).strip()]
    found_forbidden = [term for term in forbidden if term in transcript]
    metrics["forbidden_terms_found"] = found_forbidden
    if found_forbidden:
        add(findings, "fail", "transcript", "Forbidden reference terms found: " + ", ".join(found_forbidden))
    else:
        add(findings, "pass", "transcript", "No forbidden reference terms found in transcript")

    expected_text = "".join(str(seg.get("text", "")) for seg in plan.get("segments", []) or [])
    expected_units = text_units(expected_text)
    transcript_units = text_units(transcript)
    ratio = SequenceMatcher(None, expected_units, transcript_units).ratio() if expected_units else 0.0
    metrics["script_transcript_match_ratio"] = round(ratio, 4)
    if ratio < 0.72:
        add(findings, "fail", "transcript", f"Script/transcript match ratio {ratio:.2f} is too low for release")
    elif ratio < 0.82:
        add(findings, "warn", "transcript", f"Script/transcript match ratio {ratio:.2f} needs human review")


def check_media(
    audio_probe: Optional[Dict[str, Any]],
    video_probe: Optional[Dict[str, Any]],
    target: Optional[Tuple[float, float]],
    volume: Dict[str, Optional[float]],
    findings: List[Finding],
    metrics: Dict[str, Any],
) -> None:
    audio_duration = media_duration(audio_probe)
    video_duration = media_duration(video_probe)
    metrics["audio_duration_seconds"] = audio_duration
    metrics["video_duration_seconds"] = video_duration
    metrics.update(volume)

    if audio_probe is None:
        add(findings, "warn", "media", "Audio could not be probed with ffprobe")
    else:
        audio_streams = streams_of_type(audio_probe, "audio")
        if not audio_streams:
            add(findings, "fail", "media", "Audio output has no audio stream")
        else:
            stream = audio_streams[0]
            sample_rate = int(stream.get("sample_rate") or 0)
            channels = int(stream.get("channels") or 0)
            metrics["audio_sample_rate"] = sample_rate
            metrics["audio_channels"] = channels
            if sample_rate < 24000:
                add(findings, "warn", "media", f"Audio sample rate {sample_rate} is lower than recommended")
            if channels != 1:
                add(findings, "warn", "media", f"Audio channels is {channels}; mono is preferred for narration delivery")

    if video_probe is not None:
        video_streams = streams_of_type(video_probe, "video")
        if video_streams:
            stream = video_streams[0]
            metrics["video_size"] = f"{stream.get('width')}x{stream.get('height')}"
            metrics["video_fps"] = stream.get("avg_frame_rate")
        audio_streams = streams_of_type(video_probe, "audio")
        if not audio_streams:
            add(findings, "fail", "media", "Video output has no audio stream")

    if target and audio_duration is not None:
        low, high = target
        if not (low - 0.25 <= audio_duration <= high + 0.25):
            add(findings, "fail", "timing", f"Audio duration {audio_duration:.2f}s is outside target {low:g}-{high:g}s")
    if audio_duration is not None and video_duration is not None and abs(audio_duration - video_duration) > 0.35:
        add(findings, "warn", "timing", f"Audio/video duration mismatch is {abs(audio_duration - video_duration):.2f}s")

    mean_volume = volume.get("mean_volume_db")
    max_volume = volume.get("max_volume_db")
    if mean_volume is not None and not -24.0 <= mean_volume <= -12.0:
        add(findings, "warn", "loudness", f"Mean volume {mean_volume:.1f} dB is outside the practical -24 to -12 dB window")
    if max_volume is not None and max_volume > -1.0:
        add(findings, "warn", "loudness", f"Max volume {max_volume:.1f} dB is hotter than the -1 dB practical ceiling")


def check_reproducibility(root: Path, findings: List[Finding]) -> None:
    manifest_candidates = [
        root / "voice_clone_project_manifest.json",
        root / "project_manifest.json",
        root / "validation" / "voice_clone_project_manifest.json",
    ]
    if not any(path.exists() for path in manifest_candidates):
        add(findings, "warn", "reproducibility", "No filled project manifest found; use templates/voice_clone_project_manifest.json")

    rights_candidates = list(root.glob("**/VOICE_RIGHTS*")) + list(root.glob("**/*consent*"))
    if not rights_candidates:
        add(findings, "warn", "rights", "No rights/consent note found in the repository or validation folder")

    add(
        findings,
        "info",
        "speaker_similarity",
        "No embedding-based speaker similarity check is bundled; add local ECAPA/WavLM/pyannote review when available",
    )


def summarize(findings: Iterable[Finding]) -> Dict[str, int]:
    counts = {"fail": 0, "warn": 0, "pass": 0, "info": 0}
    for finding in findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
    return counts


def render_markdown(metrics: Dict[str, Any], findings: List[Finding]) -> str:
    counts = summarize(findings)
    verdict = "FAIL" if counts.get("fail", 0) else ("WARN" if counts.get("warn", 0) else "PASS")
    lines = [
        "# Voice Clone QC Report",
        "",
        f"Verdict: `{verdict}`",
        "",
        "## Metrics",
        "",
    ]
    for key in sorted(metrics):
        lines.append(f"- `{key}`: `{metrics[key]}`")
    lines.extend(["", "## Findings", "", "| Severity | Area | Message |", "|---|---|---|"])
    for finding in findings:
        lines.append(f"| {finding.severity} | {finding.area} | {finding.message} |")
    lines.append("")
    return "\n".join(lines)


def write_report(path: Path, metrics: Dict[str, Any], findings: List[Finding]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".json":
        payload = {
            "summary": summarize(findings),
            "metrics": metrics,
            "findings": [asdict(finding) for finding in findings],
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        path.write_text(render_markdown(metrics, findings), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="QC a reference-voice narration project")
    parser.add_argument("--plan", default=DEFAULT_PLAN)
    parser.add_argument("--render-log", default=DEFAULT_RENDER_LOG)
    parser.add_argument("--transcript", default=DEFAULT_TRANSCRIPT)
    parser.add_argument("--audio", default=DEFAULT_AUDIO)
    parser.add_argument("--video", default=DEFAULT_VIDEO)
    parser.add_argument("--report", help="Write a Markdown or JSON QC report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero when fail-level findings exist")
    args = parser.parse_args()

    root = Path.cwd()
    findings: List[Finding] = []
    metrics: Dict[str, Any] = {}

    plan_path = root / args.plan
    render_log_path = root / args.render_log
    transcript_path = root / args.transcript
    audio_path = root / args.audio
    video_path = root / args.video

    if not plan_path.exists():
        add(findings, "fail", "inputs", f"Missing plan file: {args.plan}")
        plan: Dict[str, Any] = {}
    else:
        plan = read_json(plan_path)
        check_plan(plan, findings, metrics)

    if render_log_path.exists():
        check_render_log(read_json(render_log_path), findings, metrics)
    else:
        add(findings, "warn", "inputs", f"Missing render log: {args.render_log}")

    if transcript_path.exists() and plan:
        check_transcript(plan, read_text(transcript_path), findings, metrics)
    else:
        add(findings, "warn", "inputs", f"Missing transcript or plan; skipped transcript QC: {args.transcript}")

    target = parse_target_duration(plan.get("target_duration_seconds")) if plan else None
    audio_probe = probe_media(audio_path)
    video_probe = probe_media(video_path)
    volume = run_volumedetect(audio_path)
    check_media(audio_probe, video_probe, target, volume, findings, metrics)
    check_reproducibility(root, findings)

    counts = summarize(findings)
    metrics["finding_summary"] = counts

    output = render_markdown(metrics, findings)
    print(output)

    if args.report:
        write_report(root / args.report, metrics, findings)

    if args.strict and counts.get("fail", 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
