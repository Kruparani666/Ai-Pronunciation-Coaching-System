import random
from typing import Dict, List, Sequence

QUIZ_QUESTIONS = [
    {
        'id': 1,
        'type': 'Phoneme identification',
        'prompt': 'Which word contains the /æ/ sound?',
        'options': ['Cat', 'Caught', 'Coat', 'Cute'],
        'answer': 'Cat',
        'explanation': 'The /æ/ sound is the short A as in "cat".',
    },
    {
        'id': 2,
        'type': 'Listening comprehension',
        'prompt': 'Listen carefully: The speaker says the word "beach". Which vowel sound is stressed?',
        'options': ['/i:/', '/ɪ/', '/eɪ/', '/ɒ/'],
        'answer': '/i:/',
        'explanation': 'The long /i:/ sound is stressed in "beach".',
    },
    {
        'id': 3,
        'type': 'Word stress detection',
        'prompt': 'Which syllable is stressed in "pronunciation"?',
        'options': ['First', 'Second', 'Third', 'Fourth'],
        'answer': 'Second',
        'explanation': 'The second syllable "-nun-" carries primary stress.',
    },
    {
        'id': 4,
        'type': 'Pronunciation matching',
        'prompt': 'Select the pair that matches the short “i” sound.',
        'options': ['Ship / Sheep', 'Stick / Shtick', 'Sit / Seat', 'Sit / Sit'],
        'answer': 'Sit / Sit',
        'explanation': 'Both words share the same vowel sound for comparison.',
    },
    {
        'id': 5,
        'type': 'Phoneme identification',
        'prompt': 'Which option shows the correct voiceless TH sound?',
        'options': ['The', 'Think', 'This', 'Those'],
        'answer': 'Think',
        'explanation': 'The verb "think" starts with the voiceless /θ/.',
    },
    {
        'id': 6,
        'type': 'Listening comprehension',
        'prompt': 'The speaker says "record" as a noun. Which syllable is stressed?',
        'options': ['First', 'Second', 'Neither', 'Both'],
        'answer': 'First',
        'explanation': 'Noun "record" stresses the first syllable.',
    },
    {
        'id': 7,
        'type': 'Word stress detection',
        'prompt': 'Which word has primary stress on the third syllable?',
        'options': ['Pronunciation', 'Controller', 'Opportunity', 'Innovate'],
        'answer': 'Opportunity',
        'explanation': 'Opportunity stresses the third syllable "-tune-".',
    },
    {
        'id': 8,
        'type': 'Pronunciation matching',
        'prompt': 'Choose the pair with identical final consonant blend.',
        'options': ['Help / held', 'Best / basket', 'Friend / bound', 'Sand / band'],
        'answer': 'Sand / band',
        'explanation': 'Both words end with the /nd/ blend.',
    },
]


def get_quiz_questions(count: int = 6) -> List[Dict[str, str]]:
    return random.sample(QUIZ_QUESTIONS, k=min(count, len(QUIZ_QUESTIONS)))


def evaluate_quiz(questions: Sequence[Dict[str, str]], answers: Dict[str, str]) -> Dict[str, object]:
    correct = 0
    details = []
    for question in questions:
        provided = answers.get(str(question['id']), '')
        is_correct = provided.strip().lower() == question['answer'].strip().lower()
        if is_correct:
            correct += 1
        details.append(
            {
                'id': question['id'],
                'prompt': question['prompt'],
                'provided': provided,
                'answer': question['answer'],
                'correct': is_correct,
                'explanation': question.get('explanation', ''),
            }
        )
    score = round((correct / len(questions)) * 100, 2) if questions else 0.0
    return {
        'score': score,
        'correct': correct,
        'total': len(questions),
        'details': details,
    }
