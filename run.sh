#!/usr/bin/env bash
# Run enhance_audio.py. Usage: ./run.sh <folder> [--preview SECONDS]
set -euo pipefail

usage() {
    cat <<USAGE
Usage: $(basename "$0") <folder> [--preview SECONDS]

Enhance the speech in every audio and video file in <folder>.

Arguments:
  <folder>            folder with audio or video files (required)
  --preview SECONDS   process only the first N seconds, writes *_preview files

Options:
  -h, --help          show this help
USAGE
}

case "${1:-}" in
    -h|--help) usage; exit 0 ;;
    ""|-*) echo "error: missing required argument <folder>" >&2; echo >&2; usage >&2; exit 2 ;;
esac

DIR="$(cd "$(dirname "$0")" && pwd)"
exec uv run "$DIR/enhance_audio.py" "$@"
