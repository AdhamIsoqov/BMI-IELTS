/**
 * part2.js — SpeakPro Part 2 (Cue Card) oqimini boshqarish
 * 2 bosqichli: 1) Tayyorgarlik (1 daqiqa), 2) Gapirish (2 daqiqa)
 * Sahifada window.SESSION_CONFIG bo'lishi kerak.
 * timer.js yuklanganidan keyin ishlatiladi.
 */

document.addEventListener('DOMContentLoaded', () => {
    const cfg = window.SESSION_CONFIG;
    if (!cfg) { console.error('SESSION_CONFIG topilmadi!'); return; }

    const question      = cfg.questions[0] || { text: '', hint: '' };
    let prepTimeLeft    = 60;
    let speakTimeLeft   = 120;
    let timerInterval   = null;
    let mediaRecorder   = null;
    let audioChunks     = [];
    let transcriptText  = "";
    let recognition     = null;

    // ─── Cue card matnini ko'rsatish ───
    const cueTopicEl       = document.getElementById('cueTopic');
    const cueTopicDimmedEl = document.getElementById('cueTopicDimmed');
    const cuePointsEl      = document.getElementById('cuePoints');

    if (cueTopicEl)       cueTopicEl.textContent       = question.text;
    if (cueTopicDimmedEl) cueTopicDimmedEl.textContent = question.text;

    if (question.hint && cuePointsEl) {
        question.hint.split('\n')
            .filter(l => l.trim())
            .forEach(p => {
                const li = document.createElement('li');
                li.textContent = p.replace(/^[•\-]\s*/, '');
                cuePointsEl.appendChild(li);
            });
    }

    // ─── Tayyorgarlik timeri ───
    const mainTimerEl = document.getElementById('mainTimer');

    timerInterval = setInterval(() => {
        prepTimeLeft--;
        if (mainTimerEl) {
            mainTimerEl.textContent =
                `${String(Math.floor(prepTimeLeft / 60)).padStart(2, '0')}:${String(prepTimeLeft % 60).padStart(2, '0')}`;
            if (prepTimeLeft <= 10) mainTimerEl.classList.add('warning');
        }
        if (prepTimeLeft <= 0) startSpeaking();
    }, 1000);

    // ─── Gapirish boshlash ───
    async function startSpeaking() {
        clearInterval(timerInterval);

        const prepState  = document.getElementById('prepState');
        const speakState = document.getElementById('speakState');
        if (prepState)  prepState.style.display  = 'none';
        if (speakState) speakState.style.display = 'block';

        // Speaking timeri
        if (mainTimerEl) {
            mainTimerEl.textContent = '02:00';
            mainTimerEl.classList.remove('warning', 'danger');
        }

        timerInterval = setInterval(() => {
            speakTimeLeft--;
            if (mainTimerEl) {
                mainTimerEl.textContent =
                    `${String(Math.floor(speakTimeLeft / 60)).padStart(2, '0')}:${String(speakTimeLeft % 60).padStart(2, '0')}`;
                if (speakTimeLeft <= 10)      mainTimerEl.classList.add('danger');
                else if (speakTimeLeft <= 30) mainTimerEl.classList.add('warning');
            }
            if (speakTimeLeft <= 0) stopSpeaking();
        }, 1000);

        // Mikrofon yozishni boshlash
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks   = [];

            mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
            mediaRecorder.onstop = () => {
                stream.getTracks().forEach(t => t.stop());
                uploadAudio();
            };
            mediaRecorder.start();

            // Speech Recognition boshlash
            transcriptText = "";
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (SpeechRecognition) {
                recognition = new SpeechRecognition();
                recognition.continuous = true;
                recognition.interimResults = false;
                recognition.lang = 'en-US';

                recognition.onresult = (event) => {
                    for (let i = event.resultIndex; i < event.results.length; ++i) {
                        if (event.results[i].isFinal) {
                            transcriptText += event.results[i][0].transcript + ' ';
                        }
                    }
                };

                recognition.onerror = (event) => {
                    console.error("Speech recognition error in Part 2:", event.error);
                };

                recognition.start();
            }
        } catch (e) {
            alert('Mikrofonga ruxsat bering! Brauzer sozlamalarini tekshiring.');
        }
    }

    // ─── Gapirish to'xtatish ───
    function stopSpeaking() {
        clearInterval(timerInterval);
        if (mediaRecorder && mediaRecorder.state !== 'inactive') {
            mediaRecorder.stop();
        }
        if (recognition) {
            try { recognition.stop(); } catch(e) {}
        }
        const speakStatusEl = document.getElementById('speakStatus');
        if (speakStatusEl) speakStatusEl.textContent = 'Yuklanmoqda...';
    }

    // ─── Audioni serverga yuklash ───
    async function uploadAudio() {
        const blob = new Blob(audioChunks, { type: 'audio/webm' });
        const fd   = new FormData();
        fd.append('audio',         blob, 'part2.webm');
        fd.append('question_id',   question.id || 0);
        fd.append('question_text', question.text);
        fd.append('part_type',     2);
        fd.append('duration',      120 - speakTimeLeft);
        fd.append('transcript',    transcriptText.trim());

        try {
            await fetch(cfg.uploadUrl, {
                method: 'POST',
                headers: { 'X-CSRFToken': cfg.csrf },
                body: fd
            });
        } catch (e) {
            console.error('Upload xatosi:', e);
        }

        const speakState = document.getElementById('speakState');
        const doneState  = document.getElementById('doneState');
        if (speakState) speakState.style.display = 'none';
        if (doneState)  doneState.style.display  = 'block';
    }

    // Global wrapper — HTML onclick uchun
    window.startSpeaking = startSpeaking;
    window.stopSpeaking  = stopSpeaking;
});
