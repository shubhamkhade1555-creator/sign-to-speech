"""Download Google's pretrained MediaPipe Gesture Recognizer model (.task).
No training required — this is the official float16 model file.
Run: py -3.10 download_model.py
"""
from __future__ import annotations
import sys
import urllib.request
from pathlib import Path

URL = (
    "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/"
    "gesture_recognizer/float16/1/gesture_recognizer.task"
)
OUT = Path(__file__).parent / "gesture_recognizer.task"


def main() -> int:
    if OUT.exists() and OUT.stat().st_size > 0:
        print(f"[skip] already present: {OUT} ({OUT.stat().st_size/1e6:.1f} MB)")
        return 0
    print(f"[get ] {URL}")
    try:
        urllib.request.urlretrieve(URL, OUT)  # noqa: S310 (trusted Google CDN)
    except Exception as e:  # noqa: BLE001
        print(f"[fail] {e}\nManual: download the URL above and save as {OUT}", file=sys.stderr)
        return 1
    print(f"[ok  ] saved {OUT} ({OUT.stat().st_size/1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
