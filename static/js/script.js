document.addEventListener('DOMContentLoaded', () => {
  const navMenu = document.getElementById('navMenu');
  const navToggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('.site-header');
  const recordBtn = document.getElementById('recordBtn');
  const stopBtn = document.getElementById('stopBtn');
  const playBtn = document.getElementById('playBtn');
  const scoreValue = document.getElementById('scoreValue');
  const scoreLabel = document.getElementById('scoreLabel');
  const waveformCanvas = document.getElementById('waveformCanvas');
  const practiceCircle = document.getElementById('practiceProgressCircle');
  const feedbackList = document.querySelector('.ai-feedback ul');
  const sentenceEl = document.getElementById('practiceSentence');
  const nextSentenceBtn = document.getElementById('nextSentenceBtn');
  const difficultySelect = document.getElementById('difficultyLevel');
  const modeSuggestedBtn = document.getElementById('modeSuggested');
  const modeCustomBtn = document.getElementById('modeCustom');
  const customBox = document.getElementById('customSentenceBox');
  const customInput = document.getElementById('customSentenceInput');
  const useCustomBtn = document.getElementById('useCustomBtn');
  const customError = document.getElementById('customError');

  let mediaRecorder;
  let audioChunks = [];
  let audioStream;
  let audioUrl;
  let animationFrame;
  let analyser;
  let audioContext;
  let currentSentence = sentenceEl?.textContent || '';
  let currentDifficulty = difficultySelect?.value || 'intermediate';
  let currentMode = 'suggested';
  let lastSuggested = currentSentence;

  const toggleNav = () => {
    if (!navMenu || !navToggle) return;
    const expanded = navToggle.getAttribute('aria-expanded') === 'true';
    navToggle.setAttribute('aria-expanded', (!expanded).toString());
    navMenu.classList.toggle('open');
  };

  navToggle?.addEventListener('click', toggleNav);
  navMenu?.querySelectorAll('a')?.forEach((link) =>
    link.addEventListener('click', () => {
      if (navMenu.classList.contains('open')) toggleNav();
    })
  );

  // Practice sentences grouped by difficulty (>=1520 total)
  const suggestedBase = [
    'She sells seashells by the seashore.',
    'Peter Piper picked a peck of pickled peppers.',
    'I wish to wash my Irish wristwatch.',
    'Red lorry, yellow lorry.',
    'Fresh fried fish, fish fresh fried.',
    'Thin sticks, thick bricks.',
    'Rolling red wagons.',
    'Green glass globes glow greenly.',
    'Lazy lizards lying like lumps.',
    'Four fine fresh fish for you.',
    'How much wood would a woodchuck chuck if a woodchuck could chuck wood?',
    'Toy boat, toy boat, toy boat.',
    'Unique New York.',
    'Proper copper coffee pot.',
    'I scream, you scream, we all scream for ice cream.',
    'Six slippery snails slid slowly seaward.',
    'Betty Botter bought some butter, but she said the butter’s bitter.',
    'Black background, brown background.',
    'Switch watch, wrist watch.',
    'Greek grapes, crisp and crunchy.',
    'Crisp crusts crackle crunchily.',
    'Two tiny tigers take two taxis to town.',
    'Rolling round red wagons roll rapidly.',
    'Fuzzy Wuzzy was a bear.',
    'Five frantic frogs fled from fifty fierce fishes.',
    'Seven slick snakes silently slithered southward.',
    'Brisk brave brigadiers brandished broad bright blades.',
    'Shy Shelly says she shall sew sheets.',
    'Can you can a can as a canner can can a can?',
    'Top chopstick shops stock top chopstick blocks.',
    'Friendly fleas and fireflies flew freely.',
    'The sun shines on shop signs.',
    'Sharp sharks seek sleek ships.',
    'Ten tiny turtles talk together.',
    'Whistle for the thistle sifter.',
    'Cedar shingles should be shaved and saved.',
    'Trickier treats trip timid talkers.',
    'Bright blue birds bring breezy bliss.',
    'Nimble gnomes knit neat knapsacks.',
    'Otters nod on oily rocks.',
    'Brass band blasts brisk beats.',
    'Quick quokkas quote quirky quips.',
    'Loud clouds crowd the sky.',
    'Ruby rubies rarely rust.',
    'Brave bees buzz by blooming basil.',
    'Proud peacocks perch politely.',
    'Zesty zebras zigzag zealously.',
  ];

  const beginnerSentences = suggestedBase.slice(0, 30);

  const intermediateSentences = [
    'How much wood would a woodchuck chuck if a woodchuck could chuck wood?',
    'Betty Botter bought some butter, but she said the butter’s bitter.',
    'Proper copper coffee pot.',
    'Nine nimble noblemen nibbling nuts.',
    'Greek grapes, crisp and crunchy.',
    'Switch watch, wrist watch.',
    'Black background, brown background.',
    'Lesser leather never weathered wetter weather better.',
    'Truly rural trail.',
    'Eleven benevolent elephants.',
    'The thirty-three thieves thought that they thrilled the throne throughout Thursday.',
    'Quick quotes quip quicker than quokkas.',
    'Daring dairy dealers dole delicious drinks.',
    'Gleaming glass glares brightly.',
    'Sly snakes slip silently through sand.',
    'Four furious friends fought for the phone.',
    'Bright brass buttons bend and break.',
    'Keen queens quickly questioned quirky kings.',
    'Big blue balloons burst briskly.',
    'Choosy chefs choose chewy cheese.',
    'Crisp crackling crackers crunch cleanly.',
    'Dizzy ducks dip and dive daily.',
    'Early egrets eat eagerly.',
    'Fleet-footed ferrets fetch feathers.',
    'Humble hummingbirds hover happily.',
    'Jolly jugglers jostle gently.',
    'Kilted knights keep keen knives.',
    'Merry marmots mimic mellow melodies.',
    'Narrow arrows narrowly miss.',
    'Rapid rabbits race round rocks.',
  ];

  const advancedSentences = [
    'How can a clam cram in a clean cream can?',
    'Six sick hicks nick six slick bricks with picks and sticks.',
    'Pad kid poured curd pulled cold.',
    'The seething sea ceaseth and thus the seething sea sufficeth us.',
    'Send toast to ten tense stout saints’ ten tall tents.',
    'A skunk sat on a stump and thunk the stump stunk, but the stump thunk the skunk stunk.',
    'If two witches would watch two watches, which witch would watch which watch?',
    'I slit the sheet, the sheet I slit, and on the slitted sheet I sit.',
    'Which wristwatches are Swiss wristwatches?',
    'Six sleek swans swam swiftly southwards.',
    'Strict strong stringy stress tests throat strength.',
    'Tricksy trios trilled truly tricky trills.',
    'Thistles sizzle in thick thickets.',
    'Gritty gravel grinds grimly under great green growth.',
    'Mixed biscuits whisk quickly while brisk winds whip.',
    'Brisk brave brigadiers brandish broad bright blades.',
    'Trapeze artists triple-twist through trembling tent tops.',
    'Smiling sphinxes spin splendid spirals.',
    'Synchronized swimmers swiftly shift sleek shapes.',
    'Polyphonic phone phrases phase fuzzy phrasers.',
    'Sally’s salon sells silky salon salves silently.',
    'Zany zealots zigzag zealously through ziplines.',
    'Rumpled rugby rugs ripple roughly in the rain.',
    'Wistful whistleblowers whisper wistfully.',
    'Cryptic scripts scribed swiftly scramble scholars.',
    'Graphene grids grip grand granular grains.',
    'Velvet vests vex vintage vocalists.',
    'Spectral sprites sprinkle sparkling speech spirals.',
    'Sphinxes sphinxlike spin spheroid speech sounds.',
    'Thorough thermal therapists thread theories thoughtfully.',
  ];

  const beginnerPool = beginnerSentences;
  const intermediatePool = intermediateSentences;
  const advancedPool = advancedSentences;

  const practicePools = {
    beginner: beginnerPool,
    intermediate: intermediatePool,
    advanced: advancedPool,
  };

  const pickSentence = () => {
    const pool = practicePools[currentDifficulty] || beginnerPool;
    if (pool.length === 0) return currentSentence;
    let next = pool[Math.floor(Math.random() * pool.length)];
    if (currentMode === 'suggested' && pool.length > 1) {
      let guard = 0;
      while (next === lastSuggested && guard < 4) {
        next = pool[Math.floor(Math.random() * pool.length)];
        guard += 1;
      }
    }
    lastSuggested = next;
    return next;
  };

  const setSentence = (text) => {
    currentSentence = text;
    if (sentenceEl) sentenceEl.textContent = text;
  };

  // Initialize the first sentence with a random pick to add variety each load
  const setMode = (mode) => {
    currentMode = mode;
    if (modeSuggestedBtn && modeCustomBtn) {
      modeSuggestedBtn.classList.toggle('active', mode === 'suggested');
      modeCustomBtn.classList.toggle('active', mode === 'custom');
    }
    if (customBox) customBox.classList.toggle('d-none', mode !== 'custom');
    if (nextSentenceBtn) nextSentenceBtn.disabled = mode !== 'suggested';
    if (mode === 'suggested') {
      setSentence(pickSentence());
    }
  };

  // Initialize mode and first sentence
  setMode('suggested');
  if (sentenceEl && currentSentence) lastSuggested = currentSentence;

  nextSentenceBtn?.addEventListener('click', () => {
    if (currentMode !== 'suggested') return;
    setSentence(pickSentence());
  });

  difficultySelect?.addEventListener('change', (e) => {
    currentDifficulty = e.target.value;
    if (currentMode === 'suggested') {
      setSentence(pickSentence());
    }
  });

  modeSuggestedBtn?.addEventListener('click', () => setMode('suggested'));
  modeCustomBtn?.addEventListener('click', () => setMode('custom'));

  useCustomBtn?.addEventListener('click', () => {
    const value = (customInput?.value || '').trim();
    if (!value) {
      customError?.classList.remove('d-none');
      return;
    }
    customError?.classList.add('d-none');
    setSentence(value);
  });

  customInput?.addEventListener('input', () => customError?.classList.add('d-none'));

  const setProgress = (circle, percent) => {
    if (!circle) return;
    const radius = circle.r.baseVal.value;
    const circumference = 2 * Math.PI * radius;
    circle.style.strokeDasharray = `${circumference} ${circumference}`;
    circle.style.strokeDashoffset = circumference - (percent / 100) * circumference;
  };

  const updateScore = (percent) => {
    if (scoreValue) scoreValue.textContent = Math.round(percent);
    if (scoreLabel) {
      scoreLabel.textContent = percent >= 90 ? 'Fluent clarity achieved!' : 'Keep refining the rhythm.';
    }
    setProgress(practiceCircle, percent);
  };

  const drawWaveform = () => {
    if (!analyser || !waveformCanvas) return;
    const ctx = waveformCanvas.getContext('2d');
    if (!ctx) return;
    const bufferLength = analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);
    analyser.getByteTimeDomainData(dataArray);
    const width = waveformCanvas.width;
    const height = waveformCanvas.height;
    ctx.fillStyle = '#0b132b';
    ctx.fillRect(0, 0, width, height);
    ctx.lineWidth = 2;
    ctx.strokeStyle = '#4cc9f0';
    ctx.beginPath();
    const sliceWidth = (width * 1.0) / bufferLength;
    let x = 0;
    for (let i = 0; i < bufferLength; i++) {
      const v = dataArray[i] / 128;
      const y = (v * height) / 2;
      if (i === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
      x += sliceWidth;
    }
    ctx.lineTo(width, height / 2);
    ctx.stroke();
    animationFrame = requestAnimationFrame(drawWaveform);
  };

  const stopVisualization = () => {
    if (animationFrame) cancelAnimationFrame(animationFrame);
  };

  const enablePlayback = (blob) => {
    if (playBtn) {
      playBtn.removeAttribute('disabled');
      audioUrl = URL.createObjectURL(blob);
    }
  };

  const playRecording = () => {
    if (!audioUrl) return;
    const audio = new Audio(audioUrl);
    audio.play();
  };

  const provideFeedback = (analysis) => {
    if (!feedbackList) return;
    feedbackList.innerHTML = '';
    const suggestions = analysis.suggestions || ['Keep breathing lightly.', 'Stay calm and breathe between phrases.'];
    suggestions.forEach((item) => {
      const li = document.createElement('li');
      li.textContent = item;
      feedbackList.appendChild(li);
    });
  };

  const uploadAudio = async (blob) => {
    if (!practiceEndpoint || !sentenceEl) {
      console.warn('practiceEndpoint or sentence element missing');
      return;
    }
    const form = new FormData();
    form.append('audio_data', blob, 'practice.webm');
    form.append('sentence', sentenceEl.textContent || '');

    try {
      console.log('Uploading audio...');
      const response = await fetch(practiceEndpoint, {
        method: 'POST',
        body: form,
      });
      if (!response.ok) {
        console.error('Upload failed with status', response.status);
        return;
      }
      const payload = await response.json();
      console.log('Upload response', payload);
      if (payload.status === 'ok' && payload.result) {
        const score = payload.result.score ?? 0;
        updateScore(score);
        provideFeedback(payload.result);
        // stay on practice page; show a button to the detailed result
        if (payload.session_id) {
          let btn = document.getElementById('result-link-btn');
          if (!btn) {
            btn = document.createElement('a');
            btn.id = 'result-link-btn';
            btn.className = 'btn btn-outline-info btn-sm ms-2';
            scoreLabel?.insertAdjacentElement('afterend', btn);
          }
          btn.href = `/result/${payload.session_id}`;
          btn.textContent = 'View detailed result';
          btn.title = 'Open the mirror mode result page with waveforms';
        }
      } else {
        console.error('Unexpected payload', payload);
      }
    } catch (err) {
      console.error('Audio upload error', err);
    }
  };

  const startRecording = async () => {
    if (!navigator.mediaDevices) {
      alert('Microphone access is not supported in this browser.');
      return;
    }
    if (!audioStream) {
      audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    }
    audioRecorderInit();
    audioChunks = [];
    mediaRecorder.start();
    animationFrame = requestAnimationFrame(drawWaveform);
    recordBtn?.classList.add('recording');
    stopBtn?.removeAttribute('disabled');
    playBtn?.setAttribute('disabled', 'disabled');
  };

  const audioRecorderInit = () => {
    if (mediaRecorder) return;
    const mime =
      MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';
    mediaRecorder = new MediaRecorder(audioStream, { mimeType: mime });
    audioContext = new AudioContext();
    const source = audioContext.createMediaStreamSource(audioStream);
    analyser = audioContext.createAnalyser();
    analyser.fftSize = 2048;
    source.connect(analyser);
    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        audioChunks.push(event.data);
      }
    };
    mediaRecorder.onstop = () => {
      const blob = new Blob(audioChunks, { type: 'audio/webm' });
      enablePlayback(blob);
      uploadAudio(blob);
      stopVisualization();
      playBtn?.removeAttribute('disabled');
      recordBtn?.classList.remove('recording');
      stopBtn?.setAttribute('disabled', 'disabled');
    };
  };

  const stopRecording = () => {
    if (mediaRecorder && mediaRecorder.state === 'recording') {
      mediaRecorder.stop();
    }
  };

  recordBtn?.addEventListener('click', startRecording);
  stopBtn?.addEventListener('click', stopRecording);
  playBtn?.addEventListener('click', playRecording);

  document.addEventListener('scroll', () => {
    if (window.scrollY > 20) {
      nav?.classList.add('shadow-lg');
    } else {
      nav?.classList.remove('shadow-lg');
    }
  });
});
