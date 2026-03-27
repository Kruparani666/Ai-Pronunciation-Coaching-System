document.addEventListener('DOMContentLoaded', () => {
  let attemptId = null;
  let timerId = null;
  let timeLeft = 300; // seconds

  const timerEl = document.getElementById('timer');
  const bodyEl = document.getElementById('quiz-body');
  const scoreEl = document.getElementById('score');
  const accEl = document.getElementById('accuracy');
  const weakEl = document.getElementById('weak-topics');
  const feedbackEl = document.getElementById('feedback-msg');
  const reviewLink = document.getElementById('review-link');

  const startTimer = () => {
    if (!timerEl) return;
    timerEl.textContent = `${timeLeft}s`;
    timerId = setInterval(() => {
      timeLeft -= 1;
      timerEl.textContent = `${timeLeft}s`;
      if (timeLeft <= 0) {
        clearInterval(timerId);
        submitQuiz(true);
      }
    }, 1000);
  };

  const renderQuestions = (questions) => {
    bodyEl.innerHTML = '';
    questions.forEach((q, idx) => {
      const opts = q.options
        .map(
          ([key, text]) =>
            `<label class="d-block mb-1"><input type="radio" name="q${q.id}" value="${key}"> ${key}. ${text}</label>`
        )
        .join('');
      bodyEl.insertAdjacentHTML(
        'beforeend',
        `<div class="card p-3" data-qid="${q.id}">
           <div class="fw-semibold mb-2">Q${idx + 1} (${q.difficulty}) · ${q.topic}</div>
           <div class="mb-2">${q.stem}</div>
           <div>${opts}</div>
         </div>`
      );
    });
  };

  const loadQuiz = async () => {
    const res = await fetch('/quiz/start_adv', { method: 'POST' });
    const data = await res.json();
    if (data.status !== 'ok') {
      alert(data.message || 'Unable to start quiz');
      return;
    }
    attemptId = data.attempt_id;
    renderQuestions(data.questions);
    timeLeft = 300;
    startTimer();
  };

  const submitQuiz = async (auto = false) => {
    clearInterval(timerId);
    const answers = Array.from(document.querySelectorAll('.card[data-qid]')).map((card) => {
      const qid = Number(card.dataset.qid);
      const checked = card.querySelector('input:checked');
      return { question_id: qid, option: checked ? checked.value : null, time_ms: 0 };
    });
    const payload = {
      attempt_id: attemptId,
      answers,
      duration_seconds: 300 - timeLeft,
    };
    const res = await fetch('/quiz/submit_adv', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (data.status === 'ok') {
      scoreEl.textContent = Math.round((data.accuracy || 0));
      accEl.textContent = (data.accuracy || 0).toFixed(1);
      weakEl.textContent = data.weak_topics.join(', ') || 'None';
      if (feedbackEl) feedbackEl.textContent = data.feedback || '';
      if (reviewLink) {
        reviewLink.href = `/quiz/review_adv/${data.attempt_id}`;
        reviewLink.classList.remove('d-none');
      }
    } else {
      alert('Submit failed');
      if (!auto) startTimer();
    }
  };

  document.getElementById('submit-btn')?.addEventListener('click', () => submitQuiz(false));
  loadQuiz();
});
