# 😴 Drowsiness Detector — Streamlit App (MediaPipe edition)

Real-time drowsiness detection using Eye Aspect Ratio (EAR) via MediaPipe.
**No dlib. No .dat files. No CMake. Works on Python 3.9–3.12.**

---

## ⚠️ Python Version Note

MediaPipe supports **Python 3.9, 3.10, 3.11, 3.12** — but NOT Python 3.13 yet.

If you have Python 3.13 installed, install Python 3.11 from https://python.org and use that.

Check your version:
```bash
python --version
```

---

## 🚀 Quick Start

### Step 1 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 2 — Run the app

```bash
streamlit run app.py
```

Your browser will open at `http://localhost:8501`

---

## 🖥 Using the App

1. Click **▶ START DETECTION**
2. Keep eyes open during the short calibration (~1 second)
3. The system alerts you when drowsiness is detected

---

## 📦 Files

| File | Description |
|------|-------------|
| `app.py` | Main Streamlit application |
| `requirements.txt` | Python dependencies |

---

## ⚠️ Troubleshooting

| Problem | Fix |
|---------|-----|
| `mediapipe` install fails | You may be on Python 3.13 — install Python 3.11 |
| Webcam not opening | Check Windows Settings → Privacy → Camera |
| Black screen | Try changing `VideoCapture(0)` to `VideoCapture(1)` in app.py |
