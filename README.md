# ML Sign-Language System for the Deaf 🖐️→🔊

Real-time webcam hand-gesture recognition that **speaks** the matching word out loud — fully **offline**, runs in ~5 minutes of setup.

Webcam → **pretrained** MediaPipe Gesture Recognizer → debounce → offline TTS.

![Python](https://img.shields.io/badge/python-3.10-blue)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-orange)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

> **Research:** This repo is the lightweight real-time **demo** for the assistive deaf-communication line of work published as *"Intelligent ML Communication System for the Deaf"* — GRENZE Journal of Engineering & Technology, Vol 11, Issue 2, 2025 (paper id 6348). [Read the paper »](https://drive.google.com/file/d/1CjGn9Y4s4CJtCOk4LphN6cvUqnchFq2p/view)
>
> *Scope note:* the published system uses a trained **CNN (OpenCV + TensorFlow)** with a haptic vibration-feedback channel for two-way deaf ↔ hearing communication. **This demo** instead uses Google's pretrained MediaPipe gesture recognizer + offline TTS — same problem space, a different (training-free) implementation meant to run instantly.

> The model file (`gesture_recognizer.task`, 8.4 MB) is Google's official release — it is **not** committed to this repo. `download_model.py` fetches it on first run.

## 🎬 Demo

A screen recording is included: [`Recording 2026-06-06 020602.mp4`](Recording%202026-06-06%20020602.mp4)
Open [`gestures_guide.html`](gestures_guide.html) in a browser for a printable gesture cheat-sheet.

## 🚀 Quick start (Windows · Python 3.10)

```powershell
py -3.10 -m pip install -r requirements.txt
py -3.10 download_model.py      # one-time: grabs gesture_recognizer.task (8.4 MB)
py -3.10 app.py                 # opens the webcam window
```

Keys: `q` quit · `m` mute / unmute speech.

> **Python 3.10 required** — MediaPipe has no wheels for 3.13 yet.

## ✋ Signs it speaks

| Sign          | Says        | How to make it                                |
|---------------|-------------|-----------------------------------------------|
| Open palm 🖐️  | Hello       | Five fingers spread, palm to camera           |
| Thumb up 👍   | Yes         | Fist, thumb pointing up                        |
| Thumb down 👎 | No          | Fist, thumb pointing down                      |
| Victory ✌️    | Peace       | Index + middle up in a V                       |
| I love you 🤟 | I love you  | Thumb, index & pinky up; middle + ring down    |
| Closed fist ✊ | Stop        | All fingers curled into a fist                 |
| Pointing up ☝️| Wait        | Only the index finger up                       |

Change wording or language by editing the `PHRASES` dict in [app.py](app.py).

## ⚙️ How it works (algorithm)

The whole pipeline is a single-pass, per-frame loop. No neural-net training, no cloud calls.

```
 ┌───────────┐  flip   ┌──────┐   ┌──────────────────────────┐   top category
 │ webcam    │ ──────► │ RGB  │ ► │ GestureRecognizer        │ ► (name, score)
 │ frame (BGR)│ mirror │ image│   │ .recognize()  [pretrained]│
 └───────────┘         └──────┘   └──────────────────────────┘        │
                                                                       ▼
                              ┌─────────────────────────────────────────────┐
                              │  GATE 1  score ≥ 0.55  AND name in PHRASES    │
                              │  GATE 2  same sign for 6 frames  (debounce)   │
                              │  GATE 3  not same phrase within 2 s (cooldown)│
                              └─────────────────────────────────────────────┘
                                                                       │ pass
                                                                       ▼
                              speak.py subprocess ─► SAPI5 / pyttsx3 ─► 🔊
```

**Step by step (per frame, `app.py:main`):**

1. **Capture & mirror** — read a BGR frame, `cv2.flip` horizontally so on-screen motion feels natural, convert to RGB, wrap in an `mp.Image`.
2. **Recognize** — `GestureRecognizer.recognize()` runs Google's pretrained graph (MediaPipe Hands → landmark embedder → gesture classifier) and returns ranked `(category_name, score)` candidates for one hand.
3. **Confidence gate** — keep the top candidate only if `score ≥ MIN_SCORE (0.55)` **and** its name is one of the 7 mapped gestures. Everything else is treated as "no sign".
4. **Debounce (stability)** — a per-frame counter `streak` increments while the same sign repeats and resets on any change. The phrase fires **only on the exact frame** `streak == STABLE_FRAMES (6)` — this kills single-frame flicker and false positives during hand transitions.
5. **Cooldown (anti-repeat)** — suppress the utterance if the *same* phrase was spoken less than `COOLDOWN_S (2.0 s)` ago, so holding a pose doesn't machine-gun the speaker.
6. **Speak (non-blocking)** — the phrase is sent to a short-lived `speak.py` **subprocess**. A new utterance is dropped if the previous process is still playing (`poll() is None`), so audio never piles up and the video loop never stalls.
7. **HUD** — overlay the live sign + score (yellow → green once stable), the big spoken word, and a `MUTED` indicator.

**Why a subprocess for TTS?** pyttsx3's SAPI5 engine driven from a background *thread* silently drops audio on Windows (COM marshaling). Speaking in a fresh *process* sidesteps that entirely and keeps the render loop responsive.

### Tunable parameters ([app.py](app.py))

| Constant         | Default | Effect                                                        |
|------------------|---------|---------------------------------------------------------------|
| `STABLE_FRAMES`  | `6`     | ↑ = steadier, fewer false fires, slower response              |
| `COOLDOWN_S`     | `2.0`   | Min seconds before the same phrase can repeat                 |
| `MIN_SCORE`      | `0.55`  | Confidence floor; ↑ = stricter, fewer detections             |
| `num_hands`      | `1`     | Hands tracked per frame                                       |

## 📁 Project structure

```
sign-to-speech/
├── app.py               # main loop: capture → recognize → debounce → speak + HUD
├── speak.py             # standalone offline TTS worker (one utterance per process)
├── download_model.py    # fetches Google's pretrained gesture_recognizer.task
├── gestures_guide.html  # visual gesture cheat-sheet
├── requirements.txt     # mediapipe / opencv / pyttsx3 / numpy<2
├── LICENSE              # MIT (code) — model is Apache-2.0, see notice
└── .gitignore
```

## ⚠️ Notes & limits

- Recognizes **7 generic hand gestures**, *not* full ASL fingerspelling. Real ASL alphabet would need a landmark classifier trained on an ASL dataset (e.g. Kaggle ASL Alphabet) on top of MediaPipe Hands — out of scope for a quick demo.
- `pyttsx3` uses Windows **SAPI5** voices (offline, no internet / API key).
- Best detection: even lighting, plain background, one hand in frame.

## 📜 License

Code: **MIT** — see [LICENSE](LICENSE). Use it however you like.
Pretrained model: **Apache-2.0** (Google MediaPipe), downloaded at runtime — not redistributed here.

> Prefer Apache-2.0 for the whole repo to match the model? Swap the `LICENSE` body; no code changes needed.
