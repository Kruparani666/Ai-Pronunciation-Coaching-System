# AI Pronunciation Coach for Language Learners

Leverage speech analysis, phoneme comparison, quizzes, and dashboard analytics to improve English pronunciation with AI guidance.

## Stack

- Backend: Flask · SQLAlchemy · MySQL · SpeechRecognition · librosa · pydub  
- AI Tools: DeepSpeech (optional), Montreal Forced Aligner (optional), CMU Pronouncing Dictionary (embedded)  
- Frontend: Bootstrap 5 · Chart.js · FontAwesome · Custom CSS/JS for recorder, quiz, dashboard

## Getting Started

1. **Create a Python virtual environment** and install dependencies:

   ```bash
   python -m venv .venv
   .venv\\Scripts\\activate
   pip install -r requirements.txt
   ```

2. **Provision MySQL** and create the schema:

   ```sql
   CREATE DATABASE pronunciation_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

3. **Configure environment variables** (optional defaults exist):

   ```bash
   set DATABASE_URL=mysql+pymysql://user:pass@localhost/pronunciation_db
   set SECRET_KEY=a-secure-secret
   ```

4. **Run the Flask application** from the project root:

   ```bash
   python -m backend.app
   ```

   The server launches on `http://127.0.0.1:5000`.

## Features

- Password-protected registration/login with bcrypt and Flask session management.  
- Dashboard with practice stats, quiz averages, Chart.js visualizations, and recent activities.  
- Pronunciation practice workflow: choose sentences, record via Web APIs, upload audio, and receive scoring/feedback data.  
- Quiz engine with phoneme, listening, stress, and matching questions plus timer/progress logic.  
- Feedback form backed by MySQL with rating capture, success messaging, and illustration.  
- Responsive UI with hero, microphone, analytics, quiz, and feedback imagery, FontAwesome icons, and themed styling.

## AI Notes

The backend imports DeepSpeech and Montreal Forced Aligner but falls back gracefully when the binaries/models are missing. Pronunciation analysis uses SpeechRecognition + librosa and compares phoneme mock data derived from a tiny CMU subset. Extend the `backend/pronunciation_engine.py` logic to plug in real DeepSpeech/MFA pipelines as needed.

## Next Steps

1. Supply actual DeepSpeech models and update the `analyze_audio` flow to use the `deepspeech` API.  
2. Configure MFA alignments with audio + transcript output to surface mispronunciation timestamps.  
3. Hook the feedback form into a moderation queue or email notification workflow.
