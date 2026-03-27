import time
import os
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from docx import Document
from docx.shared import Pt, Inches
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# ---------------- CONFIG ----------------
BASE_URL = "http://127.0.0.1:5000"
IMAGE_DIR = Path("report_images")
REPORT_NAME = "AI_Pronunciation_Coach_IEEE_Report.docx"

# Optional login (set LOGIN_ENABLED=True and fill credentials if your app requires auth)
LOGIN_ENABLED = True
LOGIN_URL = "/login"
LOGIN_EMAIL = "puttabanthikruparani@gmail.com"
LOGIN_PASSWORD = "Krupa@123"

# Optional: set a real session id for the mirror/result page; if None, mirror capture is skipped
MIRROR_SESSION_ID = None  # e.g., 42


def build_pages():
    pages = [
        ("Home", "/"),
        ("Practice", "/practice"),
        ("Recording Interface", "/practice"),
        ("Pronunciation Score Display", "/practice"),
        ("Quiz", "/start_quiz"),
        ("Leaderboard", "/leaderboard"),
        ("Analytics Dashboard", "/dashboard"),
    ]
    if MIRROR_SESSION_ID is not None:
        pages.insert(4, ("Pronunciation Mirror", f"/result/{MIRROR_SESSION_ID}"))
    return pages


# ---------------- SELENIUM SCREENSHOT ----------------
def capture_screens():
    IMAGE_DIR.mkdir(exist_ok=True)
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1400,900")

    # Prefer local driver if provided to avoid network download issues
    driver_path = os.environ.get("CHROMEDRIVER", "")
    if not driver_path:
        local_driver = Path("chromedriver.exe")
        if local_driver.exists():
            driver_path = str(local_driver)

    driver = None
    if driver_path:
        try:
            service = Service(driver_path)
            driver = webdriver.Chrome(service=service, options=opts)
            print(f"[OK] Using local ChromeDriver at {driver_path}")
        except Exception as exc:
            print(f"[WARN] Local driver failed, falling back to webdriver-manager: {exc}")

    if driver is None:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)

    # Optional login
    if LOGIN_ENABLED:
        driver.get(BASE_URL + LOGIN_URL)
        time.sleep(1)
        try:
            driver.find_element("name", "email").send_keys(LOGIN_EMAIL)
            driver.find_element("name", "password").send_keys(LOGIN_PASSWORD)
            # Try to submit
            btn = driver.find_element("css selector", "button[type=submit],input[type=submit]")
            btn.click()
            time.sleep(2)
            print("[OK] Logged in")
        except Exception as exc:
            print(f"[WARN] Login step failed or not needed: {exc}")

    for label, path in build_pages():
        url = BASE_URL + path
        driver.get(url)
        time.sleep(10)
        img_path = IMAGE_DIR / f"{label.replace(' ', '_').lower()}.png"
        driver.save_screenshot(str(img_path))
        print(f"[OK] {label} -> {img_path}")
    driver.quit()


# ---------------- WORD UTILITIES ----------------
def add_page_number(section):
    footer = section.footer
    paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    paragraph.alignment = 1  # center
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)


def add_heading(doc, text, level):
    p = doc.add_heading(text, level=level)
    p.style.font.name = "Times New Roman"
    p.style.font.size = Pt(12)


def add_body(doc, text):
    p = doc.add_paragraph(text)
    p.style.font.name = "Times New Roman"
    p.style.font.size = Pt(12)
    p.paragraph_format.space_after = Pt(6)


def add_figure(doc, path, caption):
    if not path.exists():
        add_body(doc, f"[Figure missing: {path}]")
        return
    doc.add_picture(str(path), width=Inches(5.5))
    cap = doc.add_paragraph(f"Figure: {caption}")
    cap.style.font.name = "Times New Roman"
    cap.style.font.size = Pt(11)


# ---------------- REPORT CONTENT ----------------
def build_report():
    doc = Document()

    # Title Page
    doc.add_heading(
        "AI Powered Pronunciation Coach for Language Learners with Real-Time Feedback and Progress Analytics",
        0,
    )
    add_body(doc, "Author: [Your Name]")
    add_body(doc, "Department of Computer Science & Engineering (AI)")
    add_body(doc, "Year: 2026")
    doc.add_page_break()

    # Table of Contents (placeholder)
    add_heading(doc, "Table of Contents", 1)
    add_body(doc, "[Auto-generated TOC not inserted; update in Word if desired.]")
    doc.add_page_break()

    # Abstract
    add_heading(doc, "Abstract", 1)
    add_body(
        doc,
        "This system delivers real-time, phoneme-level pronunciation feedback via a Flask backend, "
        "FFmpeg preprocessing, ASR, and Montreal Forced Aligner alignment. Users record speech in the browser "
        "(MediaRecorder), receive immediate scoring, and compare with native TTS waveforms. Adaptive quizzes, "
        "leaderboards, and dashboards provide engagement and longitudinal analytics.",
    )

    # Keywords
    add_heading(doc, "Keywords", 1)
    add_body(
        doc,
        "Artificial Intelligence; Speech Recognition; Pronunciation Evaluation; Phoneme Alignment; "
        "Montreal Forced Aligner; FFmpeg; Flask; MediaRecorder; Language Learning; Analytics.",
    )

    # Introduction
    add_heading(doc, "1. Introduction", 1)
    add_body(
        doc,
        "Pronunciation is central to intelligibility. Non-native speakers face phoneme, stress, and rhythm challenges. "
        "Traditional instruction offers limited individualized feedback. Modern ASR and alignment enable scalable, "
        "real-time, web-based coaching. This project targets low latency, interpretable feedback, and learner motivation "
        "through analytics and gamification.",
    )

    # Problem Statement
    add_heading(doc, "2. Problem Statement", 1)
    add_body(
        doc,
        "Existing tools provide coarse feedback, opaque scoring, limited analytics, and fragmented experiences. "
        "A unified, transparent, web-native system with immediate phoneme-level guidance, mirror comparison, and "
        "adaptive assessment is needed.",
    )

    # Literature Review
    add_heading(doc, "3. Literature Review", 1)
    add_body(
        doc,
        "CAPT has evolved from spectrogram drills to ASR-driven feedback. GoP metrics enable phoneme scoring; "
        "MFA provides time-aligned phonemes. Commercial apps offer feedback but are proprietary. Research emphasizes "
        "immediacy, visualization, and adaptive practice.",
    )

    # Proposed System
    add_heading(doc, "4. Proposed System", 1)
    add_body(
        doc,
        "A browser-based coach: record speech, preprocess with FFmpeg, transcribe with ASR, align with MFA, "
        "compute scores, deliver feedback, and compare with native TTS waveforms. Adaptive quizzes, leaderboards, "
        "and dashboards complete the learning loop.",
    )

    # System Architecture
    add_heading(doc, "5. System Architecture", 1)
    add_body(
        doc,
        "Frontend: HTML/CSS/Bootstrap/JS, MediaRecorder, WaveSurfer.js, Chart.js. Backend: Flask, FFmpeg/pydub, "
        "SpeechRecognition, MFA (guarded), gTTS, MySQL. Data flow: record -> blob -> preprocess -> ASR/alignment -> "
        "scoring -> JSON -> UI; audio stored in static/uploads.",
    )
    add_figure(doc, IMAGE_DIR / "home.png", "Home Page")

    # Methodology
    add_heading(doc, "6. Methodology", 1)
    add_body(
        doc,
        "Steps: (1) select sentence; (2) record via MediaRecorder; (3) FFmpeg resample to 16 kHz mono; "
        "(4) ASR transcription; (5) optional MFA alignment; (6) phoneme scoring; (7) feedback generation; "
        "(8) mirror mode dual waveform; (9) adaptive quizzes; (10) analytics storage.",
    )
    add_figure(doc, IMAGE_DIR / "practice.png", "Practice Page")
    add_figure(doc, IMAGE_DIR / "recording_interface.png", "Recording Interface")
    add_figure(doc, IMAGE_DIR / "pronunciation_score_display.png", "Pronunciation Score Display")

    # Algorithms Used
    add_heading(doc, "7. Algorithms Used", 1)
    add_body(
        doc,
        "ASR (SpeechRecognition/Google backend); MFA (GMM/HMM Viterbi alignment); scoring = phoneme match ratio "
        "+ stress check (0–100), optional duration penalty; adaptive difficulty: last-5 accuracy >80% -> Hard, "
        "<40% -> Easy; prediction: linear trend of recent accuracies.",
    )

    # Implementation Details
    add_heading(doc, "8. Implementation Details", 1)
    add_body(
        doc,
        "Stack: Python 3.13, Flask, SQLAlchemy, MySQL, FFmpeg, gTTS, SpeechRecognition; MFA guarded for stability. "
        "Endpoints: /upload_audio, /compare_pronunciation, /quiz/start_adv, /quiz/submit_adv, /admin/*.",
    )
    add_figure(doc, IMAGE_DIR / "pronunciation_mirror.png", "Pronunciation Mirror Comparison")

    # User Interface Description
    add_heading(doc, "9. User Interface Description", 1)
    add_body(
        doc,
        "Pages: Home, Practice (inline score/feedback), Result (dual waveforms), Quiz (radio cards, timer), "
        "Dashboard (charts), Leaderboard (top users), Admin (feedback/scores).",
    )
    add_figure(doc, IMAGE_DIR / "quiz.png", "Quiz Page")
    add_figure(doc, IMAGE_DIR / "leaderboard.png", "Leaderboard")
    add_figure(doc, IMAGE_DIR / "analytics_dashboard.png", "Analytics Dashboard")

    # Results and Discussion
    add_heading(doc, "10. Results and Discussion", 1)
    add_body(
        doc,
        "Local tests: 1–3 s latency for short utterances; waveform render <1 s for ≤10 s clips; phoneme tips and "
        "mirror mode aid awareness; adaptive quizzes raise difficulty after high accuracy; leaderboards motivate users.",
    )

    # Performance Evaluation
    add_heading(doc, "11. Performance Evaluation", 1)
    add_body(
        doc,
        "Metrics: phoneme accuracy, quiz accuracy, latency, waveform render time, engagement (streak/points). "
        "Observed: stable low latency; accuracy sensitive to noise; scaling requires workers/caching.",
    )

    # Advantages
    add_heading(doc, "12. Advantages", 1)
    add_body(
        doc,
        "Immediate phoneme-level feedback; mirror waveforms; adaptive quizzes; transparent, open stack; analytics "
        "and gamification; web-native (no installs).",
    )

    # Limitations
    add_heading(doc, "13. Limitations", 1)
    add_body(
        doc,
        "ASR noise sensitivity; MFA not default on Py 3.13; gTTS needs network; scalability not tuned; English focus; "
        "no denoising pipeline yet.",
    )

    # Future Enhancements
    add_heading(doc, "14. Future Enhancements", 1)
    add_body(
        doc,
        "Accent-aware feedback, denoising/VAD, offline ASR/TTS, multilingual support, prosody/emotion analysis, "
        "conversational practice, richer mastery models, PWA packaging, privacy controls.",
    )

    # Conclusion
    add_heading(doc, "15. Conclusion", 1)
    add_body(
        doc,
        "A full-stack, web-based pronunciation coach with real-time, interpretable feedback, mirror comparison, "
        "adaptive quizzes, and analytics was built on open tools. It is responsive on commodity hardware and ready for "
        "robustness/personalization extensions.",
    )

    # References
    add_heading(doc, "16. References", 1)
    refs = [
        "McAuliffe, M. et al., “Montreal Forced Aligner,” Interspeech, 2017.",
        "Witt, S., Young, S., “Phone-level Pronunciation Scoring,” Speech Communication, 2000.",
        "FFmpeg Documentation, 2026.",
        "MediaRecorder API Specification.",
        "WaveSurfer.js Documentation.",
        "gTTS Documentation.",
        "Kaldi ASR Toolkit Documentation.",
        "Coqui TTS Documentation.",
        "Vosk ASR Documentation.",
    ]
    for r in refs:
        add_body(doc, r)

    # Page numbers
    for section in doc.sections:
        add_page_number(section)

    doc.save(REPORT_NAME)
    print(f"[OK] Report saved to {REPORT_NAME}")


# ---------------- MAIN ----------------
if __name__ == "__main__":
    print("Capturing screenshots...")
    capture_screens()
    print("Building report...")
    build_report()
    print("Done.")
