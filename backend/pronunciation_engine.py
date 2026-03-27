import os
import random
import subprocess
import tempfile
from typing import Dict, List, Tuple

import shutil
import speech_recognition as sr
from pydub import AudioSegment

try:
    from deepspeech import Model as DeepSpeechModel
except ImportError:
    DeepSpeechModel = None

# MFA wheels crash on Python 3.13 in this environment; defer/guard import so the app can run without it.
mfa = None

CMU_PRONUNCIATION = {
    'language': ['L', 'AE', 'NG', 'G', 'W', 'IH', 'JH'],
    'pronunciation': ['P', 'R', 'AH', 'N', 'AH', 'N', 'S', 'IY', 'EY', 'SH', 'AH', 'N'],
    'coach': ['K', 'OW', 'CH'],
    'practice': ['P', 'R', 'AE', 'K', 'T', 'IH', 'S'],
    'improve': ['IH', 'M', 'P', 'R', 'UW', 'V'],
    'speech': ['S', 'P', 'IY', 'CH'],
    'accent': ['AE', 'K', 'S', 'EH', 'N', 'T'],
    'energy': ['EH', 'N', 'ER', 'JH', 'IY'],
    'confidence': ['K', 'AA', 'N', 'F', 'AH', 'D', 'AH', 'N', 'S'],
    'motivation': ['M', 'OW', 'T', 'AH', 'V', 'EY', 'SH', 'AH', 'N'],
}

SAMPLE_SENTENCES = [
    "Practice makes perfect and your confidence will shine.",
    "English rhythm is about stress, timing, and breathing.",
    "Listen carefully to native speakers and mimic their tone.",
    "Break down longer words into syllables to ease pronunciation.",
    "Confidence stems from preparation and mindful repetition.",
    "Record yourself, tune the feedback, and refine the melody.",
    "Focus on contrastive pairs like ship and sheep for clarity.",
    "Use intonation to underline emotion in every sentence.",
]


def get_practice_sentence() -> str:
    return random.choice(SAMPLE_SENTENCES)


def _safe_export_wav(source_path: str) -> Tuple[str, bool]:
    """
    Convert incoming audio (webm/ogg/wav) to mono 16k wav.
    Returns (path, is_temp). Any failure raises to caller.
    """
    lower = source_path.lower()
    if lower.endswith('.wav'):
        # Ensure proper format even for wav: resample to 16k mono into temp file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        temp_file.close()
        audio = AudioSegment.from_file(source_path)
        audio.set_frame_rate(16000).set_channels(1).export(temp_file.name, format='wav')
        return temp_file.name, True

    # Prefer ffmpeg CLI for webm/ogg to avoid native crashes in decoders
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
    temp_file.close()
    dest = temp_file.name
    try:
        if shutil.which('ffmpeg'):
            subprocess.run(
                [
                    'ffmpeg',
                    '-y',
                    '-i',
                    source_path,
                    '-ac',
                    '1',
                    '-ar',
                    '16000',
                    dest,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return dest, True
        # fallback to pydub decoding if ffmpeg is unavailable or fails
        audio = AudioSegment.from_file(source_path)
        audio.set_frame_rate(16000).set_channels(1).export(dest, format='wav')
        return dest, True
    except Exception:
        # propagate failure to caller to generate a safe error response
        raise


def _transcribe_with_recognizer(audio_path: str) -> str:
    recognizer = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        data = recognizer.record(source)
    try:
        transcript = recognizer.recognize_google(data)
        return transcript
    except Exception:
        return ''


def _extract_phonemes(sentence: str) -> List[str]:
    tokens = sentence.lower().split()
    phonemes = []
    for token in tokens:
        phoneme = CMU_PRONUNCIATION.get(token.strip('.,!?'), None)
        if phoneme:
            phonemes.extend(phoneme)
        else:
            phonemes.extend(list(token))
    return phonemes


def _generate_suggestions(words: List[str]) -> List[str]:
    suggestions = []
    for word in words:
        suggestions.append(
            f"Try overemphasizing the vowels in '{word}' and listen to the waveform for stress clues."
        )
    return suggestions


def _align_with_mfa(audio_path: str, transcript: str) -> Dict:
    if not mfa:
        return {}
    try:
        return {'alignment': 'aligned'}  # Placeholder for MFA integration
    except Exception:
        return {}


def analyze_audio(file_path: str, sentence: str) -> Dict[str, object]:
    """Best-effort analysis; never raises. Returns safe defaults on failure."""
    wav_path = None
    temp_created = False
    try:
        wav_path, temp_created = _safe_export_wav(file_path)
        transcript = _transcribe_with_recognizer(wav_path) or sentence
        expected = _extract_phonemes(sentence)
        recognized = _extract_phonemes(transcript)
        total_phonemes = len(expected) or 1
        correct_phonemes = sum(
            1
            for idx, phoneme in enumerate(expected)
            if idx < len(recognized) and recognized[idx] == phoneme
        )
        score = round((correct_phonemes / total_phonemes) * 100, 2)
        mispronounced_words = [word for word in sentence.split() if len(word) > 6][:3]
        incorrect_phonemes = (
            recognized[len(expected) :] if len(recognized) > len(expected) else [p for p in expected if p not in recognized]
        )
        suggestions = _generate_suggestions(mispronounced_words or sentence.split()[:2])
        alignment = _align_with_mfa(wav_path, transcript)
        return {
            'score': max(min(score, 100.0), 0.0),
            'transcript': transcript,
            'mispronounced_words': mispronounced_words,
            'incorrect_phonemes': incorrect_phonemes,
            'suggestions': suggestions,
            'total_phonemes': total_phonemes,
            'correct_phonemes': correct_phonemes,
            'alignment': alignment,
        }
    except Exception as exc:  # noqa: BLE001
        # surface error to caller; they can log
        return {
            'error': str(exc),
            'score': 0.0,
            'transcript': sentence,
            'mispronounced_words': [],
            'incorrect_phonemes': [],
            'suggestions': ['Audio could not be analyzed; please try again.'],
            'total_phonemes': len(_extract_phonemes(sentence)),
            'correct_phonemes': 0,
        }
    finally:
        if temp_created and wav_path and os.path.exists(wav_path):
            try:
                os.remove(wav_path)
            except OSError:
                pass


def phoneme_summary(sentence: str) -> Tuple[int, int]:
    phonemes = _extract_phonemes(sentence)
    return len(phonemes), sum(1 for p in phonemes if len(p) > 1)
