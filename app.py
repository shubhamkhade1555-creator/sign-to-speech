"""Sign Language -> Speech live demo.

Webcam -> MediaPipe Gesture Recognizer (pretrained) -> spoken phrase (offline TTS).

Recognized signs (out-of-box, no training):
    Open_Palm    -> "Hello"
    Closed_Fist  -> "Stop"
    Pointing_Up  -> "Wait"
    Thumb_Up     -> "Yes"
    Thumb_Down   -> "No"
    Victory      -> "Peace"
    ILoveYou     -> "I love you"

Run: py -3.10 app.py
Keys: q = quit, m = mute/unmute speech.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

HERE = Path(__file__).parent
MODEL = HERE / "gesture_recognizer.task"
SPEAK = HERE / "speak.py"

# MediaPipe category name -> phrase to speak
PHRASES: dict[str, str] = {
    "Open_Palm": "Hello",
    "Closed_Fist": "Stop",
    "Pointing_Up": "Wait",
    "Thumb_Up": "Yes",
    "Thumb_Down": "No",
    "Victory": "Peace",
    "ILoveYou": "I love you",
}

STABLE_FRAMES = 6      # frames a sign must persist before we trust it
COOLDOWN_S = 2.0       # min seconds between repeating the same phrase
MIN_SCORE = 0.55       # confidence floor


class Speaker:
    """Non-blocking offline TTS via a short-lived subprocess.

    pyttsx3's SAPI5 engine bound to a background *thread* silently drops audio
    on Windows (COM marshaling). Speaking in a fresh *process* sidesteps that
    entirely and never blocks the video loop.
    """

    def __init__(self) -> None:
        self.muted = False
        self._proc: subprocess.Popen | None = None

    def say(self, text: str) -> None:
        if self.muted:
            return
        # drop if a previous utterance is still playing (avoid pile-up)
        if self._proc is not None and self._proc.poll() is None:
            return
        self._proc = subprocess.Popen(
            [sys.executable, str(SPEAK), text],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def stop(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()


def main() -> int:
    if not MODEL.exists():
        print(f"Model missing: {MODEL}\nRun:  py -3.10 download_model.py")
        return 1

    options = vision.GestureRecognizerOptions(
        base_options=python.BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
    )
    recognizer = vision.GestureRecognizer.create_from_options(options)

    speaker = Speaker()

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # DSHOW = fast webcam open on Windows
    if not cap.isOpened():
        print("Cannot open webcam (index 0).")
        return 1

    last_sign = ""
    streak = 0
    last_spoken = ""
    last_time = 0.0

    print("Running. Show a sign. Press 'q' to quit, 'm' to mute.")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)  # mirror for natural UX
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = recognizer.recognize(mp_image)

        sign, score = "", 0.0
        if result.gestures:
            top = result.gestures[0][0]
            if top.category_name in PHRASES and top.score >= MIN_SCORE:
                sign, score = top.category_name, top.score

        # debounce: require the same sign for STABLE_FRAMES in a row
        if sign and sign == last_sign:
            streak += 1
        else:
            streak = 1 if sign else 0
            last_sign = sign

        phrase = PHRASES.get(sign, "")
        now = time.time()
        if (
            sign
            and streak == STABLE_FRAMES
            and not (phrase == last_spoken and now - last_time < COOLDOWN_S)
        ):
            speaker.say(phrase)
            last_spoken, last_time = phrase, now
            print(f"[speak] {sign} -> {phrase}")

        # HUD: small status bar + big spoken text
        status = f"{sign}  {score:.2f}" if sign else "show a sign..."
        color = (0, 255, 0) if streak >= STABLE_FRAMES else (0, 200, 255)
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 40), (0, 0, 0), -1)
        cv2.putText(frame, status, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        if phrase:
            cv2.putText(frame, phrase, (12, frame.shape[0] - 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 255, 0), 4)
        if speaker.muted:
            cv2.putText(frame, "MUTED", (frame.shape[1] - 110, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.imshow("Sign -> Speech  (q=quit, m=mute)", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("m"):
            speaker.muted = not speaker.muted

    cap.release()
    cv2.destroyAllWindows()
    speaker.stop()
    recognizer.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
