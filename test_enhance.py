"""Self-check: uv run test_enhance.py (needs FFmpeg)."""
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("enhance_audio.py")


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)],
                          check=True, capture_output=True, text=True).stdout


def video_hash(path):
    return ffmpeg("-i", path, "-map", "0:v", "-c", "copy", "-f", "md5", "-")


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    tone = ("-f", "lavfi", "-i", "sine=f=300:d=5")
    video = ("-f", "lavfi", "-i", "testsrc=d=5:s=160x120")
    ffmpeg(*video, *tone, "-c:v", "libx264", "-c:a", "aac", d / "clip.mp4")
    ffmpeg(*video, *tone, *tone, "-map", "0", "-map", "1", "-map", "2",
           "-c:v", "libx264", "-c:a", "aac", d / "two tracks.mkv")
    names = ["a.wav", "b.mp3", "c.m4a", "d.flac", "e.ogg"]
    for name in names:
        ffmpeg(*tone, d / name)
    (d / "notes.txt").write_text("ignored")

    subprocess.run([sys.executable, SCRIPT, d], check=True)
    outputs = {p.name: p.stat().st_mtime_ns for p in d.glob("*_enhanced*")}

    # second run must skip every file that already has an output, and leave it untouched
    rerun = subprocess.run([sys.executable, SCRIPT, d], check=True, capture_output=True, text=True)
    assert "0 enhanced" in rerun.stdout and "skipped" in rerun.stdout, rerun.stdout
    assert {p.name: p.stat().st_mtime_ns for p in d.glob("*_enhanced*")} == outputs

    for name in names + ["clip.mp4", "two tracks.mkv"]:
        src = d / name
        assert (d / f"{src.stem}_enhanced{src.suffix}").stat().st_size > 0, name
    for name in ["clip.mp4", "two tracks.mkv"]:
        src = d / name
        out = d / f"{src.stem}_enhanced{src.suffix}"
        assert video_hash(src) == video_hash(out), f"video changed: {name}"
    second = lambda p: ffmpeg("-i", p, "-map", "0:a:1", "-c", "copy", "-f", "md5", "-")
    assert second(d / "two tracks.mkv") == second(d / "two tracks_enhanced.mkv")
    assert not list(d.glob("*_enhanced_enhanced*"))
    print("OK")
