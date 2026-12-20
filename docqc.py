#!/usr/bin/env python3
"""Technical quality-control checks for documentary exports.

Uses FFprobe for stream metadata and FFmpeg's loudnorm filter for integrated
loudness and true-peak measurement. No third-party Python packages required.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any


@dataclass
class Check:
    name: str
    status: str  # PASS, FIX, or UNVERIFIED
    detail: str


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, text=True, capture_output=True, check=False)


def parse_frame_rate(value: str | None) -> float | None:
    if not value or value == "0/0":
        return None
    try:
        return float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return None


def probe(path: Path) -> dict[str, Any]:
    result = run([
        "ffprobe", "-v", "error", "-show_format", "-show_streams",
        "-of", "json", str(path),
    ])
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "FFprobe could not read the file")
    return json.loads(result.stdout)


def parse_loudnorm(stderr: str) -> dict[str, float]:
    """Extract the final loudnorm JSON object from FFmpeg stderr."""
    candidates = re.findall(r"\{\s*\"input_i\".*?\}", stderr, flags=re.DOTALL)
    if not candidates:
        raise RuntimeError("FFmpeg loudnorm output did not contain measurements")
    raw = json.loads(candidates[-1])
    return {
        "integrated_lufs": float(raw["input_i"]),
        "true_peak_dbtp": float(raw["input_tp"]),
        "loudness_range_lu": float(raw["input_lra"]),
        "threshold_lufs": float(raw["input_thresh"]),
    }


def measure_loudness(path: Path, target_lufs: float, max_true_peak: float) -> dict[str, float]:
    filter_spec = (
        f"loudnorm=I={target_lufs}:TP={max_true_peak}:LRA=11:print_format=json"
    )
    result = run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-vn", "-af", filter_spec, "-f", "null", "-",
    ])
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip()[-1000:] or "FFmpeg loudness check failed")
    return parse_loudnorm(result.stderr)


def evaluate(
    metadata: dict[str, Any],
    loudness: dict[str, float] | None,
    *,
    min_width: int,
    min_height: int,
    min_sample_rate: int,
    target_lufs: float,
    lufs_tolerance: float,
    max_true_peak: float,
) -> list[Check]:
    streams = metadata.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    checks: list[Check] = []

    if video:
        width = int(video.get("width") or 0)
        height = int(video.get("height") or 0)
        fps = parse_frame_rate(video.get("avg_frame_rate") or video.get("r_frame_rate"))
        checks.append(Check(
            "Video stream", "PASS",
            f"{video.get('codec_name', 'unknown')} {width}x{height}" +
            (f" at {fps:.3f} fps" if fps else ", frame rate not detected"),
        ))
        checks.append(Check(
            "Resolution",
            "PASS" if width >= min_width and height >= min_height else "FIX",
            f"{width}x{height}; minimum configured is {min_width}x{min_height}",
        ))
        checks.append(Check(
            "Frame rate", "PASS" if fps else "UNVERIFIED",
            f"{fps:.3f} fps" if fps else "FFprobe did not report a usable frame rate",
        ))
    else:
        checks.append(Check("Video stream", "FIX", "No video stream found"))

    if audio:
        sample_rate = int(audio.get("sample_rate") or 0)
        checks.append(Check(
            "Audio stream", "PASS",
            f"{audio.get('codec_name', 'unknown')}, {sample_rate} Hz, "
            f"{audio.get('channels', 'unknown')} channel(s)",
        ))
        checks.append(Check(
            "Audio sample rate",
            "PASS" if sample_rate >= min_sample_rate else "FIX",
            f"{sample_rate} Hz; minimum configured is {min_sample_rate} Hz",
        ))
    else:
        checks.append(Check("Audio stream", "FIX", "No audio stream found"))

    duration_raw = metadata.get("format", {}).get("duration")
    try:
        duration = float(duration_raw)
    except (TypeError, ValueError):
        duration = 0.0
    checks.append(Check(
        "Duration", "PASS" if duration > 0 else "FIX",
        f"{duration:.3f} seconds" if duration > 0 else "Duration is missing or zero",
    ))

    if loudness is None:
        checks.append(Check("Loudness", "UNVERIFIED", "Loudness check was skipped"))
    else:
        integrated = loudness["integrated_lufs"]
        peak = loudness["true_peak_dbtp"]
        checks.append(Check(
            "Integrated loudness",
            "PASS" if abs(integrated - target_lufs) <= lufs_tolerance else "FIX",
            f"{integrated:.2f} LUFS; target {target_lufs:.2f} ± {lufs_tolerance:.2f} LUFS",
        ))
        checks.append(Check(
            "True peak",
            "PASS" if peak <= max_true_peak else "FIX",
            f"{peak:.2f} dBTP; ceiling {max_true_peak:.2f} dBTP",
        ))
        checks.append(Check(
            "Loudness range", "PASS",
            f"{loudness['loudness_range_lu']:.2f} LU (reported, not gated)",
        ))
    return checks


def verdict(checks: list[Check]) -> str:
    if any(c.status == "FIX" for c in checks):
        return "FIX"
    if any(c.status == "UNVERIFIED" for c in checks):
        return "UNVERIFIED"
    return "PASS"


def render_markdown(path: Path, checks: list[Check]) -> str:
    lines = [
        "# Documentary QC Report",
        "",
        f"- File: `{path.name}`",
        f"- Verdict: **{verdict(checks)}**",
        "",
        "| Check | Status | Detail |",
        "|---|---|---|",
    ]
    for check in checks:
        detail = check.detail.replace("|", "\\|")
        lines.append(f"| {check.name} | {check.status} | {detail} |")
    lines.extend([
        "",
        "Technical PASS only. Factual, legal, editorial, accessibility, and rights review remain separate.",
        "",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Video file to check")
    parser.add_argument("--min-width", type=int, default=1280)
    parser.add_argument("--min-height", type=int, default=720)
    parser.add_argument("--min-sample-rate", type=int, default=44100)
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--lufs-tolerance", type=float, default=1.0)
    parser.add_argument("--max-true-peak", type=float, default=-1.5)
    parser.add_argument("--skip-loudness", action="store_true")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--report", type=Path, help="Also write the report to this path")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"UNVERIFIED: input file not found: {args.input}", file=sys.stderr)
        return 2
    for tool in ("ffprobe", "ffmpeg"):
        if shutil.which(tool) is None:
            print(f"UNVERIFIED: required tool not found on PATH: {tool}", file=sys.stderr)
            return 2

    try:
        metadata = probe(args.input)
        loudness = None
        if not args.skip_loudness:
            loudness = measure_loudness(args.input, args.target_lufs, args.max_true_peak)
    except (RuntimeError, json.JSONDecodeError) as exc:
        print(f"UNVERIFIED: {exc}", file=sys.stderr)
        return 2

    checks = evaluate(
        metadata, loudness,
        min_width=args.min_width,
        min_height=args.min_height,
        min_sample_rate=args.min_sample_rate,
        target_lufs=args.target_lufs,
        lufs_tolerance=args.lufs_tolerance,
        max_true_peak=args.max_true_peak,
    )
    result = verdict(checks)
    if args.format == "json":
        output = json.dumps({
            "file": str(args.input),
            "verdict": result,
            "checks": [asdict(c) for c in checks],
        }, indent=2)
    else:
        output = render_markdown(args.input, checks)
    print(output)
    if args.report:
        args.report.write_text(output + "\n", encoding="utf-8")
    return {"PASS": 0, "FIX": 1, "UNVERIFIED": 2}[result]


if __name__ == "__main__":
    raise SystemExit(main())
