import streamlit as st
import cv2
import numpy as np
import time
import threading
import winsound
import mediapipe as mp
from mediapipe.python.solutions.face_mesh import FaceMesh as MpFaceMesh

# ── Sound alert ──────────────────────────────
def _play_alert():
    """Urgent descending beep pattern — runs in a daemon thread."""
    for freq, dur in [(1200, 180), (900, 180), (600, 300)]:
        winsound.Beep(freq, dur)

def play_alert():
    t = threading.Thread(target=_play_alert, daemon=True)
    t.start()

st.set_page_config(page_title="Drowsiness Detector", page_icon="😴", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Rajdhani:wght@600;700&display=swap');
body, .stApp { background-color: #0a0f1e; color: #e0e8ff; }
h1, h2, h3 { font-family: 'Rajdhani', sans-serif; letter-spacing: 2px; }
.metric-box {
    background: linear-gradient(135deg, #0d1a2e, #112240);
    border: 1px solid #1e3a5f; border-radius: 10px;
    padding: 18px 24px; font-family: 'Share Tech Mono', monospace; margin-bottom: 12px;
}
.metric-label { color: #5588bb; font-size: 12px; letter-spacing: 3px; text-transform: uppercase; }
.metric-value { color: #00d4ff; font-size: 2rem; font-weight: bold; }
.status-active  { color: #00ff88; font-size: 2rem; font-family: 'Rajdhani', sans-serif; font-weight: 700; letter-spacing: 4px; }
.status-warning { color: #ffaa00; font-size: 2rem; font-family: 'Rajdhani', sans-serif; font-weight: 700; letter-spacing: 4px; }
.status-drowsy  { color: #ff3366; font-size: 2rem; font-family: 'Rajdhani', sans-serif; font-weight: 700; letter-spacing: 4px; animation: blink 0.5s step-start infinite; }
@keyframes blink { 50% { opacity: 0; } }
.bar-bg { background: #0d1a2e; border-radius: 6px; height: 18px; width: 100%; border: 1px solid #1e3a5f; }
.bar-fill-active  { background: linear-gradient(90deg, #00ff88, #00d4ff); border-radius: 6px; height: 18px; }
.bar-fill-warning { background: linear-gradient(90deg, #ffaa00, #ff6600); border-radius: 6px; height: 18px; }
.bar-fill-drowsy  { background: linear-gradient(90deg, #ff3366, #ff0000); border-radius: 6px; height: 18px; }
.stButton > button {
    background: linear-gradient(135deg, #00aaff, #0055ff); color: white; border: none;
    border-radius: 8px; font-family: 'Rajdhani', sans-serif; font-size: 1.1rem;
    font-weight: 700; letter-spacing: 2px; padding: 10px 28px; width: 100%; margin-top: 6px;
}
.info-text { color: #5588bb; font-family: 'Share Tech Mono', monospace; font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)

# ── EAR ─────────────────────────────────────(Eye aspect Ratio)
def EAR(eye):
    eye = np.array(eye, dtype=float)
    A = np.linalg.norm(eye[1] - eye[5])
    B = np.linalg.norm(eye[2] - eye[4])
    C = np.linalg.norm(eye[0] - eye[3])
    return (A + B) / (2.0 * C) if C != 0 else 0.3

LEFT_EYE_IDX  = [33, 160, 158, 133, 153, 144]
RIGHT_EYE_IDX = [362, 385, 387, 263, 373, 380]

# ── Session state ────────────────────────────
if "running"   not in st.session_state: st.session_state.running   = False
if "alert_log" not in st.session_state: st.session_state.alert_log = []

# ── Header ───────────────────────────────────
st.markdown("<h1 style='text-align:center;color:#00d4ff;margin-bottom:0;'>😴 DROWSINESS DETECTOR</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#5588bb;font-family:Share Tech Mono,monospace;letter-spacing:3px;margin-top:0;'>REAL-TIME EYE ASPECT RATIO · MEDIAPIPE BACKEND</p>", unsafe_allow_html=True)
st.divider()

# ── Sidebar ──────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ SETTINGS")
    frame_check  = st.slider("Frames before alert", 5, 30, 10)
    calib_frames = st.slider("Calibration frames",  10, 60, 30)
    st.divider()
    st.markdown("### 📋 Alert Log")
    if st.session_state.alert_log:
        for e in st.session_state.alert_log[-8:][::-1]:
            st.markdown(f"<span class='info-text'>{e}</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='info-text'>No alerts yet.</span>", unsafe_allow_html=True)
    if st.button("🗑 Clear Log"):
        st.session_state.alert_log = []

# ── Layout ───────────────────────────────────
col_cam, col_stats = st.columns([3, 1])
with col_cam:    cam_placeholder = st.empty()
with col_stats:
    st.markdown("### 📊 LIVE STATS")
    ear_box = st.empty(); thresh_box = st.empty()
    score_box = st.empty(); bar_box = st.empty(); status_box = st.empty()

bc1, bc2 = st.columns(2)
with bc1: start_btn = st.button("▶ START DETECTION")
with bc2: stop_btn  = st.button("⏹ STOP")

if start_btn: st.session_state.running = True
if stop_btn:  st.session_state.running = False

# ── Detection loop ───────────────────────────
if st.session_state.running:
    face_mesh = MpFaceMesh(
        max_num_faces=1, refine_landmarks=False,
        min_detection_confidence=0.5, min_tracking_confidence=0.5)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.error("❌ Cannot open webcam. Check camera permissions.")
        st.session_state.running = False
        st.stop()

    # Calibration(detects normal eyes)
    cam_placeholder.info(f"🔄 Calibrating ({calib_frames} frames)… Keep eyes OPEN!")
    cal = []
    for _ in range(calib_frames):
        ret, frame = cap.read()
        if not ret: continue
        h, w, _ = frame.shape
        res = face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if res.multi_face_landmarks:
            for fl in res.multi_face_landmarks:
                pts = [(int(lm.x*w), int(lm.y*h)) for lm in fl.landmark]
                cal.append((EAR([pts[i] for i in LEFT_EYE_IDX]) +
                             EAR([pts[i] for i in RIGHT_EYE_IDX])) / 2)

    base_thr = (np.mean(cal) * 0.75) if cal else 0.22
    cam_placeholder.success(f"✅ Calibrated! Threshold: {base_thr:.3f}")
    time.sleep(0.8)

    counter = 0; EAR_HIST = []; ear = 0.30; was_drowsy = False; last_beep = 0
    # Main Detection Loop
    while st.session_state.running:
        ret, frame = cap.read()
        if not ret: break
        h, w, _ = frame.shape
        res = face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        face_found = False
        # Detect face and calculate EAR
        if res.multi_face_landmarks:
            for fl in res.multi_face_landmarks:
                pts = [(int(lm.x*w), int(lm.y*h)) for lm in fl.landmark]
                le = [pts[i] for i in LEFT_EYE_IDX]
                re = [pts[i] for i in RIGHT_EYE_IDX]
                ear = (EAR(le) + EAR(re)) / 2
                face_found = True
                for pt in le + re:
                    cv2.circle(frame, pt, 2, (0,220,255), -1)
        
        EAR_HIST.append(ear)
        if len(EAR_HIST) > 50: EAR_HIST.pop(0)
        dyn_thr = max(base_thr, np.mean(EAR_HIST) * 0.75)
        # Count consecutive frames with closed eyes
        counter = counter + 1 if (face_found and ear < dyn_thr) else 0
        score   = min(100, int(counter / frame_check * 100))
        # Update status based on score
        if score > 80:
            status, cbgr, css = "DROWSY!", (0,0,255), "status-drowsy"
            if not was_drowsy:
                st.session_state.alert_log.append(f"[{time.strftime('%H:%M:%S')}] ⚠ DROWSY")
                was_drowsy = True
            # Repeat beep every 2 s while still drowsy
            now = time.time()
            if now - last_beep >= 2.0:
                play_alert()
                last_beep = now
        elif score > 50:
            status, cbgr, css = "WARNING", (0,165,255), "status-warning"; was_drowsy = False
        else:
            status, cbgr, css = "ACTIVE",  (0,255,0),   "status-active";  was_drowsy = False
        # Handle no face detected
        if not face_found:
            status, cbgr, css = "NO FACE", (100,100,100), "status-active"
        # Display metrics
        cv2.putText(frame, f"EAR:{ear:.2f}",    (15,35),  cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
        cv2.putText(frame, f"THR:{dyn_thr:.2f}", (15,65), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,220,0),   2)
        cv2.putText(frame, f"Score:{score}",     (15,95), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,220,0),   2)
        cv2.putText(frame, status,               (15,140),cv2.FONT_HERSHEY_SIMPLEX, 1.4, cbgr,           3)
        # Display video feed
        cam_placeholder.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), channels="RGB", use_container_width=True)
        # Update progress bar
        bc = "bar-fill-drowsy" if score>80 else ("bar-fill-warning" if score>50 else "bar-fill-active")
        ear_box.markdown(   f"<div class='metric-box'><div class='metric-label'>EAR</div><div class='metric-value'>{ear:.3f}</div></div>", unsafe_allow_html=True)
        thresh_box.markdown(f"<div class='metric-box'><div class='metric-label'>THRESHOLD</div><div class='metric-value'>{dyn_thr:.3f}</div></div>", unsafe_allow_html=True)
        score_box.markdown( f"<div class='metric-box'><div class='metric-label'>DROWSINESS SCORE</div><div class='metric-value'>{score}</div></div>", unsafe_allow_html=True)
        bar_box.markdown(   f"<div class='bar-bg'><div class='{bc}' style='width:{score}%;'></div></div>", unsafe_allow_html=True)
        status_box.markdown(f"<div style='text-align:center;margin-top:16px;'><span class='{css}'>{status}</span></div>", unsafe_allow_html=True)
        time.sleep(0.03)
    # Release camera and stop detection
    cap.release()
    cam_placeholder.info("⏹ Detection stopped.")

else:
    cam_placeholder.markdown("""
    <div style='background:#0d1a2e;border:1px solid #1e3a5f;border-radius:12px;padding:80px;text-align:center;'>
        <div style='font-size:4rem;'>📷</div>
        <div style='font-family:Rajdhani,sans-serif;color:#5588bb;font-size:1.4rem;letter-spacing:3px;margin-top:12px;'>CAMERA FEED INACTIVE</div>
        <div style='color:#334466;font-family:Share Tech Mono,monospace;font-size:0.85rem;margin-top:8px;'>Press ▶ START DETECTION to begin</div>
    </div>""", unsafe_allow_html=True)
