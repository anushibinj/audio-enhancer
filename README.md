# audio-enhancer

Cleans up and loudness-normalizes the speech in audio and video files.
Video streams are always copied without re-encoding. Input files are never
changed or overwritten.

## Requirements

- [uv](https://docs.astral.sh/uv/) to run the Python scripts. Nothing is installed with pip.
- [FFmpeg](https://ffmpeg.org/) on your PATH, with `ffmpeg` and `ffprobe`.

Install FFmpeg:

- macOS: `brew install ffmpeg`
- Debian or Ubuntu: `sudo apt install ffmpeg`
- Windows: `winget install ffmpeg`

Check it works with `ffmpeg -version`.

## Usage

Enhance every supported file in a folder:

```sh
uv run enhance_audio.py <folder>
```

Or use the wrapper, which prints usage when `<folder>` is missing:

```sh
./run.sh <folder> [--preview SECONDS]
```

For each input `clip.mp4` the script writes `clip_enhanced.mp4` next to it.
Progress is printed for each file. Files that already have an output are skipped.
Files whose names already end in `_enhanced` or `_preview` are skipped.
Only the top level of the folder is scanned.

### Preview

`--preview SECONDS` processes only the first N seconds and writes `<name>_preview.<ext>`.
Use it to check the result before running on full files:

```sh
uv run enhance_audio.py <folder> --preview 30
```

### Self-check

```sh
uv run test_enhance.py
```

It creates its own sample files in a temporary folder, runs the script twice,
checks that the video is unchanged, and prints `OK` when everything passes.

## Supported formats

Input and output use the same extension.

| Container or audio | Audio encoder |
| --- | --- |
| `.mp4`, `.mov`, `.mkv`, `.m4v`, `.m4a`, `.aac` | AAC, 192 kbps |
| `.webm`, `.opus` | Opus, 192 kbps |
| `.ogg` | Vorbis, 192 kbps |
| `.mp3`, `.avi` | MP3, 192 kbps |
| `.wav` | 24-bit PCM |
| `.flac` | FLAC |

## Limits

- Only the first audio track is enhanced. Other audio tracks, subtitles and
  attachments are copied unchanged.
- Video is always stream-copied (`-c copy`), so video quality and size are preserved.
- Enhanced audio is resampled to 48 kHz.
- Audio is normalized to -14 LUFS with a true-peak ceiling of about -1.5 dB, which suits YouTube.
- A file with no audio, or with silent audio, is reported as failed and skipped.
- A file whose output already exists (`_enhanced`, or `_preview` in preview mode) is
  skipped, so reruns only process new files. To redo a file, delete its output first.
- Unsupported extensions are ignored.
