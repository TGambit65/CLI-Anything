"""Review utilities for verifying subtitle consistency against reference scripts."""

import subprocess
import shutil
import re
from typing import Dict, Any

def build_review_report(subtitle_path: str, script_path: str) -> Dict[str, Any]:
    """Compare subtitle content against a reference script.
    
    Returns a report containing the match status and a normalized difference ratio.
    """
    try:
        with open(subtitle_path, 'r', encoding='utf-8') as f:
            sub_text = f.read()
        with open(script_path, 'r', encoding='utf-8') as f:
            script_text = f.read()
    except IOError as e:
        return {"status": "error", "diff_ratio": 1.0, "error": str(e)}

    # Strip SRT timing/indices for comparison
    clean_sub = re.sub(r'\d+\n\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}\n', '', sub_text)
    clean_sub = clean_sub.strip()
    clean_script = script_text.strip()

    if clean_sub.lower() == clean_script.lower():
        return {"status": "pass", "diff_ratio": 0.0}

    # Calculate a simple word-level Jaccard distance for the diff ratio
    sub_words = set(re.findall(r'\w+', clean_sub.lower()))
    script_words = set(re.findall(r'\w+', clean_script.lower()))
    
    intersection = sub_words.intersection(script_words)
    union = sub_words.union(script_words)
    
    diff_ratio = 1.0 - (len(intersection) / len(union)) if union else 1.0
    
    return {"status": "fail", "diff_ratio": diff_ratio}

def ensure_subtitle_consistency(subtitle_path: str, script_path: str, max_diff_ratio: float = 0.1):
    """Raise RuntimeError if subtitle and script drift exceeds the threshold."""
    report = build_review_report(subtitle_path, script_path)
    if report["status"] == "error":
        raise RuntimeError(f"Review file error: {report['error']}")
    
    if report["diff_ratio"] > max_diff_ratio:
        raise RuntimeError(f"Subtitle/script review failed: drift {report['diff_ratio']:.2f} exceeds {max_diff_ratio}")

def render_preview_frame(video_path: str, subtitle_path: str, at: str, output_path: str) -> str:
    """Render a single frame at timestamp 'at' with subtitles using ffmpeg.
    
    Args:
        video_path: Path to source video.
        subtitle_path: Path to .srt or .ass file.
        at: Timestamp (e.g., '00:00:05.000').
        output_path: Where to save the rendered PNG.
    """
    # FFmpeg filter for subtitles requires the path to be escaped/quoted correctly for the filtergraph.
    # For simple paths, we just use the path.
    cmd = [
        "ffmpeg", "-ss", at, "-i", video_path,
        "-vf", f"subtitles={subtitle_path}",
        "-frames:v", "1",
        "-y", output_path
    ]
    
    subprocess.run(cmd, check=True, capture_output=True)
    return output_path
