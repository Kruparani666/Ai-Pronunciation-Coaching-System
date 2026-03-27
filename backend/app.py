from __future__ import annotations

import json
import os
import random
import statistics
import tempfile
import time
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from backend.auth import bcrypt, hash_password, verify_password
from sqlalchemy import func
from backend.models import (
    Feedback,
    PracticeSession,
    QuizScore,
    User,
    Question,
    QuizAttempt,
    AttemptAnswer,
    TopicStat,
    db,
)
from backend.pronunciation_engine import (
    SAMPLE_SENTENCES,
    analyze_audio,
    get_practice_sentence,
    phoneme_summary,
)
from backend.quiz_engine import evaluate_quiz, get_quiz_questions
from gtts import gTTS
import shutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = PROJECT_ROOT / 'templates'
STATIC_DIR = PROJECT_ROOT / 'static'


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(TEMPLATE_DIR),
        static_folder=str(STATIC_DIR),
        static_url_path='/static',
    )
    app.logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))
    app.secret_key = os.environ.get('SECRET_KEY', 'ai-pronunciation-coach-secret')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://root:Krupa%408686@localhost/pronunciation_db',
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    uploads_dir = STATIC_DIR / 'uploads'
    uploads_dir.mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    bcrypt.init_app(app)
    app.jinja_env.globals['datetime'] = datetime
    with app.app_context():
        db.create_all()
    return app


app = create_app()


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to view this page.', 'warning')
            return redirect(url_for('login'))
        return func(*args, **kwargs)

    return wrapper


def current_user() -> User | None:
    user_id = session.get('user_id')
    if not user_id:
        return None
    return db.session.get(User, user_id)


# ----------------- Advanced Quiz Helpers ----------------- #


def get_recent_flags(user_id: int, limit: int = 5) -> list[bool]:
    return [
        row[0]
        for row in db.session.query(AttemptAnswer.is_correct)
        .join(QuizAttempt, AttemptAnswer.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == user_id)
        .order_by(AttemptAnswer.id.desc())
        .limit(limit)
    ]


def adaptive_difficulty(flags: list[bool]) -> str:
    if not flags:
        return 'Easy'  # start gently if we have no history
    acc = sum(flags) / len(flags) * 100
    if acc > 80:
        return 'Hard'
    if acc < 40:
        return 'Easy'
    return 'Medium'


def pick_questions(difficulty: str, limit: int = 10) -> list[Question]:
    order = [difficulty, 'Medium', 'Easy', 'Hard']  # fallback sequence
    seen = set()
    for diff in order:
        if diff in seen:
            continue
        seen.add(diff)
        qs = (
            Question.query.filter_by(difficulty=diff)
            .order_by(func.rand())
            .limit(limit)
            .all()
        )
        if qs:
            return qs
    return []


def level_for_points(points: int) -> str:
    if points >= 1500:
        return 'Master'
    if points >= 500:
        return 'Expert'
    return 'Beginner'


def predict_next_score(user_id: int) -> float:
    attempts = QuizAttempt.query.filter_by(user_id=user_id).order_by(QuizAttempt.id.desc()).limit(20).all()
    if not attempts:
        return 50.0
    last_scores = [a.accuracy or 0 for a in attempts]
    avg = sum(last_scores) / len(last_scores)
    trend = last_scores[0] - last_scores[-1] if len(last_scores) > 1 else 0
    estimate = avg + (trend * 0.2)
    return max(0.0, min(100.0, estimate))


@app.context_processor
def inject_user():
    return {'current_user': current_user()}


@app.route('/')
def index():
    return render_template(
        'index.html',
        sentence_preview=SAMPLE_SENTENCES[:3],
        homepage_stats={
            'practice': len(SAMPLE_SENTENCES),
            'quizzes': len(get_quiz_questions(count=6)),
            'coaches': 3,
        },
    )


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not all([name, email, password, confirm]):
            flash('Please complete every field.', 'danger')
            return redirect(url_for('register'))
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))
        if User.query.filter_by(email=email).first():
            flash('An account with that email already exists.', 'warning')
            return redirect(url_for('register'))

        user = User(name=name, email=email, password_hash=hash_password(password))
        db.session.add(user)
        db.session.commit()
        session['user_id'] = user.id
        flash('Welcome! Your pronunciation journey starts now.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if not user or not verify_password(user.password_hash, password):
            flash('Email or password is incorrect.', 'danger')
            return redirect(url_for('login'))
        session['user_id'] = user.id
        flash('Logged in successfully.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    user = current_user()
    practices = PracticeSession.query.filter_by(user_id=user.id).order_by(PracticeSession.date.desc()).all()
    quizzes = QuizScore.query.filter_by(user_id=user.id).order_by(QuizScore.date.desc()).all()
    total_practices = len(practices)
    average_practice = round(sum(p.score for p in practices) / total_practices, 2) if total_practices else 0.0
    total_quizzes = len(quizzes)
    average_quiz = round(sum(q.score for q in quizzes) / total_quizzes, 2) if total_quizzes else 0.0
    practice_chart_labels = [p.date.strftime('%b %d') for p in practices[-5:]]
    practice_chart_scores = [p.score for p in practices[-5:]]
    quiz_chart_labels = [q.date.strftime('%b %d') for q in quizzes[-5:]]
    quiz_chart_scores = [q.score for q in quizzes[-5:]]

    activities = []
    for practice in practices[:5]:
        activities.append(
            {
                'type': 'Practice',
                'title': practice.sentence,
                'score': practice.score,
                'date': practice.date.strftime('%b %d %H:%M'),
            }
        )
    for quiz in quizzes[:5]:
        activities.append(
            {
                'type': 'Quiz',
                'title': quiz.category or 'Pronunciation Quiz',
                'score': quiz.score,
                'date': quiz.date.strftime('%b %d %H:%M'),
            }
        )
    activities = sorted(activities, key=lambda x: x['date'], reverse=True)[:5]

    return render_template(
        'dashboard.html',
        stats={
            'total_practices': total_practices,
            'average_practice': average_practice,
            'average_quiz': average_quiz,
            'recent_quizzes': total_quizzes,
        },
        practice_chart=json.dumps(
            {'labels': practice_chart_labels, 'scores': practice_chart_scores}
        ),
        quiz_chart=json.dumps({'labels': quiz_chart_labels, 'scores': quiz_chart_scores}),
        activities=activities,
    )


@app.route('/practice')
@login_required
def practice():
    return render_template(
        'practice.html',
        sentence=get_practice_sentence(),
        sentence_bank=SAMPLE_SENTENCES,
    )


@app.route('/upload_audio', methods=['POST'])
@login_required
def upload_audio():
    audio_file = request.files.get('audio_data')
    sentence = request.form.get('sentence', '').strip()
    if not audio_file or not sentence:
        return jsonify({'status': 'error', 'message': 'Please record audio and select a sentence.'}), 400

    # Limit size to avoid crashes on huge payloads (e.g., >10MB)
    audio_file.stream.seek(0, os.SEEK_END)
    size = audio_file.stream.tell()
    audio_file.stream.seek(0)
    if size > 10 * 1024 * 1024:
        return jsonify({'status': 'error', 'message': 'Audio too large; please record a shorter clip.'}), 413

    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.webm')
    try:
        audio_file.save(temp_file.name)
        temp_file.close()
        # persist user audio
        ts = int(time.time() * 1000)
        user_rel = f'uploads/user_{current_user().id}_{ts}.webm'
        user_abs = STATIC_DIR / user_rel
        shutil.copy(temp_file.name, user_abs)

        # generate native TTS
        native_rel = f'uploads/native_{current_user().id}_{ts}.mp3'
        native_abs = STATIC_DIR / native_rel
        try:
            tts = gTTS(sentence, lang='en')
            tts.save(native_abs)
        except Exception as exc:
            app.logger.exception('TTS generation failed: %s', exc)
            native_rel = None

        analysis = analyze_audio(temp_file.name, sentence)

        if analysis.get('error'):
            app.logger.error('Audio analysis failed: %s', analysis['error'])

        practice = PracticeSession(
            user_id=current_user().id,
            sentence=sentence,
            transcript=analysis.get('transcript', sentence),
            score=analysis.get('score', 0.0),
            mispronounced=', '.join(analysis.get('mispronounced_words', [])),
            incorrect_phonemes=', '.join(analysis.get('incorrect_phonemes', [])),
            suggestions=' | '.join(analysis.get('suggestions', [])),
            user_audio_path=user_rel,
            native_audio_path=native_rel,
        )
        db.session.add(practice)
        db.session.commit()
        feedback_msg = 'Good pronunciation' if analysis.get('score', 0) >= 80 else 'Keep practicing'
        return jsonify(
            {
                'status': 'ok',
                'result': analysis,
                'session_id': practice.id,
                'score': analysis.get('score', 0),
                'feedback': feedback_msg,
                'user_audio': url_for('static', filename=user_rel) if user_rel else None,
                'native_audio': url_for('static', filename=native_rel) if native_rel else None,
            }
        )
    except Exception as exc:  # noqa: BLE001
        app.logger.exception('Failed to process uploaded audio: %s', exc)
        db.session.rollback()
        return jsonify({'status': 'error', 'message': 'Audio could not be processed; please try again.'}), 500
    finally:
        try:
            os.remove(temp_file.name)
        except OSError:
            pass


@app.route('/analyze_pronunciation', methods=['POST'])
@login_required
def analyze_pronunciation():
    payload = request.get_json() or {}
    sentence = payload.get('sentence') or get_practice_sentence()
    phoneme_count, vowel_count = phoneme_summary(sentence)
    return jsonify(
        {
            'sentence': sentence,
            'phoneme_count': phoneme_count,
            'vowel_count': vowel_count,
            'suggestion': 'Slow down and focus on the highlighted phonemes to improve clarity.',
        }
    )


@app.route('/compare_pronunciation', methods=['POST'])
@login_required
def compare_pronunciation():
    audio_file = request.files.get('audio_data')
    sentence = request.form.get('sentence', '').strip()
    if not audio_file or not sentence:
        return jsonify({'status': 'error', 'message': 'Missing audio or sentence'}), 400
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.webm')
    try:
        audio_file.save(temp_file.name)
        temp_file.close()
        ts = int(time.time() * 1000)
        user_rel = f'uploads/user_compare_{current_user().id}_{ts}.webm'
        user_abs = STATIC_DIR / user_rel
        shutil.copy(temp_file.name, user_abs)

        native_rel = f'uploads/native_compare_{current_user().id}_{ts}.mp3'
        native_abs = STATIC_DIR / native_rel
        tts = gTTS(sentence, lang='en')
        tts.save(native_abs)

        return jsonify(
            {
                'status': 'ok',
                'user_audio': url_for('static', filename=user_rel),
                'native_audio': url_for('static', filename=native_rel),
            }
        )
    except Exception as exc:  # noqa: BLE001
        app.logger.exception('Compare pronunciation failed: %s', exc)
        return jsonify({'status': 'error', 'message': 'Unable to process audio'}), 500
    finally:
        try:
            os.remove(temp_file.name)
        except OSError:
            pass

# ----------------- Advanced Quiz Routes ----------------- #


@app.route('/quiz/adv')
@login_required
def quiz_adv_page():
    return render_template('quiz_adv.html')


@app.route('/quiz/start_adv', methods=['POST'])
@login_required
def start_quiz_adv():
    user = current_user()
    flags = get_recent_flags(user.id)
    difficulty = adaptive_difficulty(flags)
    questions = pick_questions(difficulty, limit=8)
    if not questions:
        return jsonify({'status': 'error', 'message': 'No questions available.'}), 400

    attempt = QuizAttempt(user_id=user.id, total=len(questions), difficulty_used=difficulty)
    db.session.add(attempt)
    db.session.commit()

    q_payload = []
    for q in questions:
        options = [('A', q.option_a), ('B', q.option_b), ('C', q.option_c), ('D', q.option_d)]
        random.shuffle(options)
        q_payload.append(
            {
                'id': q.id,
                'topic': q.topic,
                'difficulty': q.difficulty,
                'stem': q.stem,
                'options': options,
            }
        )
    return jsonify({'status': 'ok', 'attempt_id': attempt.id, 'difficulty': difficulty, 'questions': q_payload})


@app.route('/quiz/submit_adv', methods=['POST'])
@login_required
def submit_quiz_adv():
    data = request.get_json() or {}
    attempt_id = data.get('attempt_id')
    answers = data.get('answers', [])
    duration_seconds = data.get('duration_seconds', 0)
    attempt = QuizAttempt.query.get_or_404(attempt_id)
    if attempt.user_id != current_user().id:
        return jsonify({'status': 'error', 'message': 'Unauthorized'}), 403

    correct = 0
    weak_topics = {}
    strong_topics = {}
    for ans in answers:
        q = Question.query.get(ans.get('question_id'))
        if not q:
            continue
        user_opt = ans.get('option')
        is_corr = user_opt == q.correct_option
        correct += 1 if is_corr else 0
        aa = AttemptAnswer(
            attempt_id=attempt.id,
            question_id=q.id,
            user_option=user_opt,
            is_correct=is_corr,
            time_taken_ms=ans.get('time_ms', 0),
        )
        db.session.add(aa)

        ts = TopicStat.query.filter_by(user_id=attempt.user_id, topic=q.topic).first()
        if not ts:
            ts = TopicStat(user_id=attempt.user_id, topic=q.topic, attempts=0, correct=0)
        ts.attempts += 1
        if is_corr:
            ts.correct += 1
        ts.last_updated = datetime.utcnow()
        db.session.add(ts)
        ratio = ts.correct / ts.attempts if ts.attempts else 0
        if is_corr:
            strong_topics[q.topic] = ratio
        else:
            weak_topics[q.topic] = ratio

    attempt.score = correct
    attempt.accuracy = (correct / attempt.total) * 100 if attempt.total else 0
    attempt.duration_seconds = duration_seconds
    attempt.finished_at = datetime.utcnow()
    db.session.commit()

    # gamification: points + streak + level
    user = current_user()
    user.points = user.points + correct * 10
    user.level = level_for_points(user.points)
    if correct == attempt.total:
        user.streak += 1
    else:
        user.streak = 0
    db.session.add(user)
    db.session.commit()

    feedback = 'Great job!' if attempt.accuracy >= 80 else 'Keep practicing to improve accuracy.'
    return jsonify(
        {
            'status': 'ok',
            'score': attempt.score,
            'accuracy': attempt.accuracy,
            'weak_topics': list(weak_topics.keys()),
            'strong_topics': list(strong_topics.keys()),
            'feedback': feedback,
            'attempt_id': attempt.id,
        }
    )


@app.route('/quiz/review_adv/<int:attempt_id>')
@login_required
def review_quiz_adv(attempt_id: int):
    attempt = QuizAttempt.query.get_or_404(attempt_id)
    if attempt.user_id != current_user().id:
        return redirect(url_for('dashboard_adv'))
    answers = AttemptAnswer.query.filter_by(attempt_id=attempt_id).all()
    return render_template('quiz_review.html', attempt=attempt, answers=answers)


@app.route('/dashboard_adv')
@login_required
def dashboard_adv():
    user = current_user()
    attempts = QuizAttempt.query.filter_by(user_id=user.id).order_by(QuizAttempt.finished_at.desc()).all()
    total = len(attempts)
    avg_score = statistics.mean([a.score for a in attempts]) if attempts else 0
    avg_acc = statistics.mean([a.accuracy for a in attempts if a.accuracy is not None]) if attempts else 0
    weekly = attempts[:10]
    topic_rows = TopicStat.query.filter_by(user_id=user.id).all()
    weak = sorted(topic_rows, key=lambda t: t.correct / t.attempts if t.attempts else 0)[:3]
    strong = sorted(topic_rows, key=lambda t: t.correct / t.attempts if t.attempts else 0, reverse=True)[:3]
    prediction = predict_next_score(user.id)
    return render_template(
        'dashboard_adv.html',
        total=total,
        avg_score=avg_score,
        avg_acc=avg_acc,
        weak=weak,
        strong=strong,
        weekly=weekly,
        prediction=prediction,
    )


@app.route('/leaderboard')
def leaderboard():
    users = (
        db.session.query(
            User.id,
            User.name,
            func.max(QuizAttempt.score).label('best_score'),
            func.max(QuizAttempt.accuracy).label('best_accuracy'),
            func.min(QuizAttempt.duration_seconds).label('fastest'),
        )
        .join(QuizAttempt, QuizAttempt.user_id == User.id)
        .group_by(User.id)
        .order_by(func.max(QuizAttempt.score).desc(), func.max(QuizAttempt.accuracy).desc())
        .limit(10)
        .all()
    )
    return render_template('leaderboard.html', users=users)


@app.route('/start_quiz')
@login_required
def start_quiz():
    questions = get_quiz_questions(count=6)
    session['current_quiz'] = questions
    return render_template('quiz.html', questions=questions)


@app.route('/submit_quiz', methods=['POST'])
@login_required
def submit_quiz():
    payload = request.get_json() or {}
    answers = payload.get('answers', {})
    questions = session.get('current_quiz', [])
    result = evaluate_quiz(questions, answers)
    quiz_record = QuizScore(
        user_id=current_user().id,
        score=result['score'],
        category='Interactive Quiz',
    )
    db.session.add(quiz_record)
    db.session.commit()
    return jsonify({'status': 'ok', 'result': result})


@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        message = request.form.get('message', '').strip()
        rating = int(request.form.get('rating', 5))
        if not all([name, email, message]):
            flash('Please fill out every field.', 'danger')
            return redirect(url_for('feedback'))
        entry = Feedback(name=name, email=email, message=message, rating=rating)
        db.session.add(entry)
        db.session.commit()
        flash('Thanks for sharing feedback! Our coach will follow up soon.', 'success')
        return redirect(url_for('feedback'))
    return render_template('feedback.html')


@app.route('/result/<int:session_id>')
@login_required
def result(session_id):
    practice = PracticeSession.query.get_or_404(session_id)
    return render_template('result.html', practice=practice)


# ----------------- Admin Panel ----------------- #


@app.route('/admin')
def admin():
    return render_template('admin.html')


@app.route('/admin/feedback')
def admin_feedback():
    rows = Feedback.query.order_by(Feedback.id.desc()).all()
    return render_template('admin_feedback.html', feedback=rows)


@app.route('/admin/scores')
def admin_scores():
    scores = (
        db.session.query(QuizScore.id, User.name.label('username'), QuizScore.score, QuizScore.date)
        .join(User, User.id == QuizScore.user_id)
        .order_by(QuizScore.id.desc())
        .all()
    )
    return render_template('admin_scores.html', scores=scores)


if __name__ == '__main__':
    app.run(debug=True)
