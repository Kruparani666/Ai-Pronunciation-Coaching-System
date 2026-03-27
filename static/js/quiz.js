const submitQuizButton = document.getElementById('submitQuiz');
const quizForm = document.getElementById('quizForm');
const resultSummary = document.getElementById('resultSummary');
const resultDetails = document.getElementById('resultDetails');

window.updateQuizResults = (result) => {
  if (!result) return;
  if (resultSummary) {
    resultSummary.textContent = `Score: ${Math.round(result.score)} / 100 (${result.correct}/${result.total} correct)`;
  }
  if (resultDetails) {
    resultDetails.innerHTML = '';
    (result.details || []).forEach((item) => {
      const li = document.createElement('li');
      li.className = 'list-group-item d-flex justify-content-between align-items-start';
      li.innerHTML = `<div>
        <div class="fw-semibold">${item.prompt}</div>
        <div class="small text-muted">Your answer: ${item.provided || '—'}</div>
        <div class="small">Correct: ${item.answer}</div>
        <div class="small text-muted">${item.explanation || ''}</div>
      </div>
      <span class="badge ${item.correct ? 'bg-success' : 'bg-danger'}">${item.correct ? 'Correct' : 'Wrong'}</span>`;
      resultDetails.appendChild(li);
    });
  }
};

const submitQuiz = async (event) => {
  event?.preventDefault();
  if (!submitQuizButton) return;
  submitQuizButton.setAttribute('disabled', 'disabled');
  submitQuizButton.textContent = 'Submitting...';

  const answers = {};
  quizForm?.querySelectorAll("input[type='radio']:checked").forEach((input) => {
    const name = input.name || '';
    const qid = name.startsWith('q') ? name.slice(1) : null;
    if (qid) answers[qid] = input.value;
  });

  try {
    const response = await fetch(window.quizEndpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers }),
    });
    const payload = await response.json();
    if (payload.status === 'ok') {
      window.updateQuizResults(payload.result);
      const scoreCircleValue = document.getElementById('quizScoreValue');
      const progressCircle = document.getElementById('quizProgressCircle');
      const scoreNum = payload.result?.score ?? 0;
      if (scoreCircleValue) scoreCircleValue.textContent = Math.round(scoreNum);
      if (progressCircle) {
        const radius = progressCircle.r.baseVal.value;
        const circumference = 2 * Math.PI * radius;
        progressCircle.style.strokeDasharray = `${circumference} ${circumference}`;
        progressCircle.style.strokeDashoffset = circumference - (scoreNum / 100) * circumference;
      }
    } else {
      throw new Error('Quiz failed');
    }
  } catch (error) {
    if (resultSummary) {
      resultSummary.textContent = 'Unable to submit the quiz. Please try again.';
    }
  } finally {
    submitQuizButton.removeAttribute('disabled');
    submitQuizButton.textContent = 'Submit Quiz';
  }
};

quizForm?.addEventListener('submit', submitQuiz);
