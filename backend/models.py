from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(125), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    points = db.Column(db.Integer, default=0)
    level = db.Column(db.String(50), default='Beginner')
    streak = db.Column(db.Integer, default=0)

    practice_sessions = db.relationship('PracticeSession', backref='user', lazy=True)
    quiz_scores = db.relationship('QuizScore', backref='user', lazy=True)
    quiz_attempts = db.relationship('QuizAttempt', backref='user', lazy=True)

    def __repr__(self):
        return f"<User {self.email}>"


class PracticeSession(db.Model):
    __tablename__ = 'practice_sessions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    sentence = db.Column(db.String(500), nullable=False)
    transcript = db.Column(db.String(500))
    score = db.Column(db.Float, nullable=False)
    mispronounced = db.Column(db.String(512))
    incorrect_phonemes = db.Column(db.String(512))
    suggestions = db.Column(db.String(512))
    date = db.Column(db.DateTime, default=datetime.utcnow)
    user_audio_path = db.Column(db.String(255))
    native_audio_path = db.Column(db.String(255))

    def to_dict(self):
        return {
            'id': self.id,
            'sentence': self.sentence,
            'score': self.score,
            'mispronounced': self.mispronounced,
            'incorrect_phonemes': self.incorrect_phonemes,
            'suggestions': self.suggestions,
            'transcript': self.transcript,
            'date': self.date.isoformat()
        }


class QuizScore(db.Model):
    __tablename__ = 'quiz_scores'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    score = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(120))
    date = db.Column(db.DateTime, default=datetime.utcnow)


class Feedback(db.Model):
    __tablename__ = 'feedback'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)


# --- Advanced quiz system ---


class Question(db.Model):
    __tablename__ = 'questions'

    id = db.Column(db.Integer, primary_key=True)
    topic = db.Column(db.String(120))
    difficulty = db.Column(db.Enum('Easy', 'Medium', 'Hard', name='difficulty_enum'), default='Medium')
    stem = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.Text, nullable=False)
    option_b = db.Column(db.Text, nullable=False)
    option_c = db.Column(db.Text, nullable=False)
    option_d = db.Column(db.Text, nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)
    explanation = db.Column(db.Text)
    source = db.Column(db.Enum('manual', 'ai_generated', name='question_source'), default='manual')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class QuizAttempt(db.Model):
    __tablename__ = 'quiz_attempts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    score = db.Column(db.Integer, default=0)
    total = db.Column(db.Integer, nullable=False)
    accuracy = db.Column(db.Float)
    duration_seconds = db.Column(db.Integer)
    difficulty_used = db.Column(db.Enum('Easy', 'Medium', 'Hard', name='difficulty_enum'), default='Medium')
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    finished_at = db.Column(db.DateTime)
    answers = db.relationship('AttemptAnswer', backref='attempt', lazy=True)


class AttemptAnswer(db.Model):
    __tablename__ = 'attempt_answers'

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey('quiz_attempts.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    user_option = db.Column(db.String(1))
    is_correct = db.Column(db.Boolean)
    time_taken_ms = db.Column(db.Integer)

    question = db.relationship('Question')


class TopicStat(db.Model):
    __tablename__ = 'topic_stats'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    topic = db.Column(db.String(120), nullable=False)
    attempts = db.Column(db.Integer, default=0)
    correct = db.Column(db.Integer, default=0)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User')
    __table_args__ = (db.UniqueConstraint('user_id', 'topic', name='uq_user_topic'),)
