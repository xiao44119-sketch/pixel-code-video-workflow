#!/usr/bin/env python3
"""
V6.6 Studio BGM Scout — acoustic fingerprinting, ranking, 12s audition slicing,
and 4s RMS energy profiling for local / JianYing music libraries.
"""
import argparse
import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".flac")


def resolve_bin(name: str, env_key: str) -> str:
    local_bin = Path.home() / ".local/bin" / name
    return (
        os.environ.get(env_key)
        or shutil.which(name)
        or (str(local_bin) if local_bin.exists() else None)
        or name
    )


FFMPEG = resolve_bin("ffmpeg", "FFMPEG_BIN")
FFPROBE = resolve_bin("ffprobe", "FFPROBE_BIN")


def probe_duration(path: Path) -> float:
    p = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float((p.stdout or "").strip() or 0.0)
    except ValueError:
        return 0.0


def classify_mood(bpm: float, pulse: float, centroid: float, low_r: float) -> str:
    if centroid < 950 and pulse < 0.56:
        return "PIANO/AMBIENT"
    if pulse >= 0.55 and centroid >= 1350:
        return "EPIC/ORCH"
    if pulse >= 0.45 and low_r >= 0.30:
        return "PULSE/FINANCE"
    if centroid < 1200:
        return "DARK/ATMOSPHERE"
    return "CINEMATIC/DRIVE"


def fingerprint(path: Path, dur: float) -> Optional[Dict[str, object]]:
    ss = max(4.0, min(dur * 0.25, 25.0))
    cmd = [
        FFMPEG, "-v", "error", "-ss", f"{ss:.2f}", "-t", "30",
        "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    if len(x) < 16000 * 10:
        return None

    n_fft, hop = 1024, 512
    frames = np.lib.stride_tricks.sliding_window_view(x, n_fft)[::hop]
    win = np.hanning(n_fft).astype(np.float32)
    mag = np.abs(np.fft.rfft(frames * win, axis=1))
    freqs = np.fft.rfftfreq(n_fft, 1.0 / 16000.0)
    spec_sum = np.sum(mag, axis=1) + 1e-9
    centroid = float(np.mean(np.sum(mag * freqs[None, :], axis=1) / spec_sum))
    low_r = float(np.mean(np.sum(mag[:, freqs < 250], axis=1) / spec_sum))

    flux = np.maximum(0, np.diff(mag, axis=0)).sum(axis=1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fps = 16000.0 / hop
    min_lag, max_lag = int(fps * 60 / 160), int(fps * 60 / 80)
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1 :]
    ac /= ac[0] + 1e-9
    sub_ac = ac[min_lag : max_lag + 1]
    best_idx = int(np.argmax(sub_ac))
    pulse = float(sub_ac[best_idx])
    bpm = float(60.0 * fps / (min_lag + best_idx))

    fr_rms = np.sqrt(np.mean(frames ** 2, axis=1))
    dyn = float(np.std(fr_rms) / (np.mean(fr_rms) + 1e-9))

    dur_ok = 1.0 if dur >= 150 else (0.75 if dur >= 100 else 0.45)
    bpm_ok = 1.0 if 98 <= bpm <= 150 else 0.65
    cent_ok = 1.0 if 700 <= centroid <= 2300 else 0.65
    score = pulse * dur_ok * bpm_ok * cent_ok * (1.0 + low_r)

    return {
        "name": path.name,
        "path": str(path),
        "dur": round(dur, 1),
        "bpm": round(bpm, 1),
        "pulse": round(pulse, 3),
        "centroid": round(centroid),
        "low": round(low_r, 2),
        "dyn": round(dyn, 2),
        "mood": classify_mood(bpm, pulse, centroid, low_r),
        "score": score,
    }


def print_energy_profile(path: Path) -> None:
    """Print 4-second bucket RMS profile so editors can locate drops & outros accurately."""
    dur = probe_duration(path)
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
    ).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    step_n = 16000 * 4
    print(f"=== Energy Profile: {path.name} (dur={dur:.1f}s) ===")
    for i in range(0, max(0, len(x) - 16000), step_n):
        seg = x[i : i + step_n]
        r = float(np.sqrt(np.mean(seg ** 2)))
        bar = "#" * int(min(40, r * 140))
        print(f"  {i / 16000.0:5.1f}s | {r:.3f} | {bar}")


def collect_tracks(dirs: List[Path], min_dur: float) -> List[Tuple[Path, float]]:
    seen = set()
    tracks: List[Tuple[Path, float]] = []
    for d in dirs:
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if p.is_file() and p.suffix.lower() in AUDIO_EXTS and p.stat().st_size > 300_000:
                rp = str(p.resolve())
                if rp in seen:
                    continue
                seen.add(rp)
                dur = probe_duration(p)
                if dur >= min_dur:
                    tracks.append((p, dur))
    return tracks


def main() -> None:
    ap = argparse.ArgumentParser(description="V6.6 BGM Acoustic Scout & Energy Profiler")
    ap.add_argument("--dir", action="append", default=[], help="Extra music directories to scan")
    ap.add_argument("--min-dur", type=float, default=60.0, help="Minimum duration in seconds (default: 60)")
    ap.add_argument("--top", type=int, default=15, help="Top candidates to list (default: 15)")
    ap.add_argument("--slice", type=int, default=0, help="Export 12s audition MP3s for top N tracks")
    ap.add_argument("--ss", type=float, default=25.0, help="Audition slice start offset in seconds")
    ap.add_argument("--out", default=str(ROOT / "assets/scratch/bgm_audit"), help="Audition slice output dir")
    ap.add_argument("--profile", default="", help="Print 4s RMS energy profile for a single track")
    args = ap.parse_args()

    if args.profile:
        print_energy_profile(Path(args.profile).expanduser())
        return

    scan_dirs = [Path(d).expanduser() for d in args.dir] if args.dir else [
        ROOT / "assets/imported/bgm",
        Path.home() / "Movies/JianyingPro/User Data/Cache/music",
    ]
    candidates = collect_tracks(scan_dirs, args.min_dur)
    print(f"Scanning {len(candidates)} candidate tracks (>= {args.min_dur:.0f}s)...")

    rows: List[Dict[str, object]] = []
    for p, dur in candidates:
        fp = fingerprint(p, dur)
        if fp:
            rows.append(fp)

    rows.sort(key=lambda r: float(r["score"]), reverse=True)
    shown = rows[: args.top]
    for idx, r in enumerate(shown, 1):
        print(
            f"{idx:2d}. {str(r['name'])[:34]:34s} | {r['dur']:5.1f}s | "
            f"bpm={r['bpm']:5.1f} | pulse={r['pulse']:.3f} | cent={r['centroid']:4d} | "
            f"low={r['low']:.2f} | dyn={r['dyn']:.2f} | {r['mood']:15s} | {r['path']}"
        )

    if args.slice > 0 and shown:
        out_dir = Path(args.out).expanduser()
        out_dir.mkdir(parents=True, exist_ok=True)
        for idx, r in enumerate(shown[: args.slice], 1):
            src = Path(str(r["path"]))
            ss = min(args.ss, max(0.0, float(r["dur"]) - 14.0))
            dst = out_dir / f"{idx:02d}_{src.stem[:20]}_{int(float(r['dur']))}s.mp3"
            subprocess.run(
                [FFMPEG, "-y", "-v", "error", "-ss", f"{ss:.1f}", "-t", "12",
                 "-i", str(src), "-ac", "2", "-b:a", "96k", str(dst)],
                check=True,
            )
        print(f"✓ Exported {min(args.slice, len(shown))} audition slices -> {out_dir}")


if __name__ == "__main__":
    main()
