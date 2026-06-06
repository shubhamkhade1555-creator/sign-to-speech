"""Tiny standalone TTS worker. Speaks argv[1] then exits.
Run in its own process so SAPI5/COM never clashes with the video thread.
Usage: python speak.py "hello"
"""
import sys

import pyttsx3


def main() -> int:
    text = sys.argv[1] if len(sys.argv) > 1 else ""
    if not text:
        return 0
    engine = pyttsx3.init()
    engine.setProperty("rate", 170)
    engine.say(text)
    engine.runAndWait()
    engine.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
