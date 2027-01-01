# /// script
# requires-python = ">=3.9"
# ///
"""Enhance the speech audio of media files with FFmpeg. Video streams are copied, never re-encoded."""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Tune the sound here. Filters run top to bottom.
CLEANUP = ",".join([
    "highpass=f=80",                              # remove rumble
    "afftdn=nr=10:nf=-40",                        # reduce steady background noise
    "equalizer=f=250:t=q:w=1:g=-3",               # cut muddiness
    "equalizer=f=3000:t=q:w=1:g=3",               # add clarity
    "highshelf=f=9000:g=2",                       # add sparkle
    "deesser=i=0.3",                              # soften harsh "s" sounds
    "acompressor=threshold=-18dB:ratio=3:attack=10:release=150:makeup=2",
])
TARGET = "I=-14:TP=-1.5:LRA=11"                   # -14 LUFS suits YouTube
LIMITER = "alimiter=limit=0.84:level=false"       # ceiling of about -1.5 dB
CODECS = {  # output extension -> audio encoder
    ".mp4": "aac", ".mov": "aac", ".mkv": "aac", ".m4v": "aac", ".m4a": "aac", ".aac": "aac",
    ".webm": "libopus", ".opus": "libopus", ".ogg": "libvorbis",
    ".mp3": "libmp3lame", ".avi": "libmp3lame", ".wav": "pcm_s24le", ".flac": "flac",
}


def measure(src, length):
    """First pass: measure loudness after cleanup so the second pass is accurate."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats", *length, "-i", str(src), "-map", "0:a:0",
           "-af", f"{CLEANUP},loudnorm={TARGET}:print_format=json", "-f", "null", "-"]
    log = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if log.returncode:
        raise RuntimeError(f"FFmpeg could not read the audio of {src}:\n{log.stderr[-1500:]}")
    return json.loads(log.stderr[log.stderr.rindex("{"):log.stderr.rindex("}") + 1])


def out_path(src, preview):
    suffix = "_preview" if preview else "_enhanced"
    return src.with_name(f"{src.stem}{suffix}{src.suffix}")


def log(msg):
    print(msg, flush=True)  # flush so progress shows even when output is piped


def enhance(src, preview):
    length = ["-t", str(preview)] if preview else []
    out = out_path(src, preview)
    start = time.monotonic()
    log("  measuring loudness")
    m = measure(src, length)
    if m["input_i"] == "-inf":
        raise RuntimeError("silent audio, nothing to enhance")
    log(f"  input loudness {m['input_i']} LUFS, target -14 LUFS")
    loudnorm = (f"loudnorm={TARGET}:linear=true"
                f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
                f":offset={m['target_offset']}")
    # Copy every stream, then re-encode only the first audio track.
    log(f"  encoding to {out.name} (video copied, not re-encoded)")
    try:
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *length, "-i", str(src),
            "-map", "0", "-map", "-0:d", "-c", "copy",
            "-filter:a:0", f"{CLEANUP},{loudnorm},{LIMITER},aresample=48000",
            "-c:a:0", CODECS[src.suffix.lower()], "-b:a:0", "192k", str(out),
        ], check=True)
    except BaseException:
        out.unlink(missing_ok=True)  # never leave a half-written file behind
        raise
    log(f"  done in {time.monotonic() - start:.1f}s")


def find_media(folder):
    return sorted(
        f for f in folder.iterdir()
        if f.is_file() and f.suffix.lower() in CODECS
        and not f.stem.endswith(("_enhanced", "_preview"))
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="folder with audio or video files")
    parser.add_argument("--preview", type=int, metavar="SECONDS",
                        help="process only the first N seconds, to test settings")
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("FFmpeg is not installed or not on PATH.")
    if not args.folder.is_dir():
        sys.exit(f"Not a folder: {args.folder}")
    files = find_media(args.folder)
    if not files:
        sys.exit(f"No audio or video files in {args.folder}")
    mode = f"first {args.preview}s preview" if args.preview else "full files"
    log(f"Found {len(files)} file(s) in {args.folder} ({mode}).")
    enhanced, skipped, failed = 0, 0, []
    for i, f in enumerate(files, 1):
        log(f"[{i}/{len(files)}] {f.name}")
        out = out_path(f, args.preview)
        if out.exists():  # never re-enhance, never overwrite an existing output
            log(f"  skipped, {out.name} already exists")
            skipped += 1
            continue
        try:
            enhance(f, args.preview)
            enhanced += 1
        except (RuntimeError, subprocess.CalledProcessError) as e:
            print(f"  FAILED {f.name}: {e}", file=sys.stderr, flush=True)
            failed.append(f.name)
    log(f"Finished: {enhanced} enhanced, {skipped} skipped, {len(failed)} failed.")
    if failed:
        sys.exit(f"{len(failed)} failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
