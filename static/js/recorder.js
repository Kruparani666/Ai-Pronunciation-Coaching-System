const recordBtn = document.getElementById('recordBtn');
const recordLabel = document.getElementById('recordLabel');
const nextSentenceBtn = document.getElementById('nextSentence');
const sentenceElement = document.getElementById('practiceSentence');
const mispronouncedList = document.getElementById('mispronouncedList');
const suggestionList = document.getElementById('suggestionList');
const scoreBar = document.getElementById('scoreBar');
const scoreValue = document.getElementById('scoreValue');
const transcriptBlock = document.getElementById('transcriptBlock');
const analysisForm = document.getElementById('analysisForm');
const analysisResult = document.getElementById('analysisResult');
const waveformCanvas = document.getElementById('waveformCanvas');
const waveformCtx = waveformCanvas.getContext('2d');

let mediaRecorder;
let audioChunks = [];
let recording = false;
let animation;
const sentenceBank = [];

const fillSentenceBank = () => {
  const bankElements = document.querySelectorAll('.practice-snippet p');
  bankElements.forEach((elem) => sentenceBank.push(elem.textContent.trim()));
};

const randomColor = () => `rgba(255,255,255,${(Math.random() * 0.3 + 0.2).toFixed(2)})`;

const drawWave = () => {
  waveformCtx.clearRect(0, 0, waveformCanvas.width, waveformCanvas.height);
  const width = waveformCanvas.width;
  const height = waveformCanvas.height;
  const sliceWidth = width / 20;
  let x = 0;
  for (let i = 0; i < 20; i += 1) {
    const y = Math.random() * height;
    waveformCtx.fillStyle = randomColor();
    waveformCtx.fillRect(x, height - y, sliceWidth - 2, y);
    x += sliceWidth;
  }
  animation = requestAnimationFrame(drawWave);
};

const stopWave = () => {
  cancelAnimationFrame(animation);
  waveformCtx.clearRect(0, 0, waveformCanvas.width, waveformCanvas.height);
};

const populateSentence = () => {
  if (!sentenceBank.length) return;
  sentenceElement.textContent = sentenceBank[Math.floor(Math.random() * sentenceBank.length)];
};

const resetResult = () => {
  mispronouncedList.innerHTML = '';
  suggestionList.innerHTML = '';
  scoreBar.style.width = '0%';
  scoreValue.textContent = '--';
  transcriptBlock.textContent = '';
};

const handleDataAvailable = (event) => {
  if (event.data.size > 0) {
    audioChunks.push(event.data);
  }
};

const handleStopRecording = async () => {
  stopWave();
  const blob = new Blob(audioChunks, { type: 'audio/webm' });
  const formData = new FormData();
  formData.append('audio_data', blob, 'practice.webm');
  formData.append('sentence', sentenceElement.textContent.trim());
  try {
    const res = await fetch(practiceEndpoint, {
      method: 'POST',
      body: formData,
    });
    const payload = await res.json();
    if (payload.status === 'ok') {
      const result = payload.result;
      const score = Math.round(result.score);
      scoreBar.style.width = `${score}%`;
      scoreValue.textContent = `${score}%`;
      mispronouncedList.innerHTML = '';
      suggestionList.innerHTML = '';
      result.mispronounced_words.forEach((word) => {
        const li = document.createElement('li');
        li.textContent = word;
        mispronouncedList.appendChild(li);
      });
      result.suggestions.forEach((tip) => {
        const li = document.createElement('li');
        li.textContent = tip;
        suggestionList.appendChild(li);
      });
      transcriptBlock.textContent = `Transcript: ${result.transcript}`;
    }
  } catch (error) {
    console.error('Audio upload error', error);
  } finally {
    audioChunks = [];
    recording = false;
    recordLabel.textContent = 'Start Recording';
    recordBtn.classList.remove('btn-outline-light');
    recordBtn.classList.add('btn-danger');
  }
};

const startRecording = async () => {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunks = [];
    mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.addEventListener('dataavailable', handleDataAvailable);
    mediaRecorder.addEventListener('stop', handleStopRecording);
    mediaRecorder.start();
    drawWave();
    recording = true;
    recordLabel.textContent = 'Stop & Analyze';
    recordBtn.classList.remove('btn-danger');
    recordBtn.classList.add('btn-outline-light');
  } catch (err) {
    console.error('Recording error', err);
  }
};

if (recordBtn) {
  recordBtn.addEventListener('click', () => {
    if (recording) {
      mediaRecorder.stop();
    } else {
      resetResult();
      startRecording();
    }
  });
}

if (nextSentenceBtn) {
  nextSentenceBtn.addEventListener('click', () => {
    populateSentence();
  });
}

if (analysisForm) {
  analysisForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const formData = new FormData(analysisForm);
    const sentenceValue = formData.get('sentence');
    const sentence = sentenceValue ? sentenceValue.toString().trim() : '';
    if (!sentence) {
      analysisResult.textContent = 'Please enter a sentence first.';
      return;
    }
    try {
      const response = await fetch(analyzeEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ sentence }),
      });
      const data = await response.json();
      analysisResult.textContent = `${data.sentence} · ${data.phoneme_count} phonemes detected. ${data.suggestion}`;
    } catch (error) {
      analysisResult.textContent = 'Unable to analyze the sentence right now.';
    }
  });
}

fillSentenceBank();
