/**
 * recorder.js — SpeakPro MediaRecorder moduli
 * Part 1 va Part 3 uchun umumiy audio yozish logikasi.
 * Ishlatish uchun sahifada SESSION_CONFIG obyekti bo'lishi kerak:
 *   SESSION_CONFIG = { sessionId, partNum, uploadUrl, csrf, questions, isMock }
 */

class SpeakRecorder {
    constructor(config) {
        this.sessionId   = config.sessionId;
        this.partNum     = config.partNum;
        this.uploadUrl   = config.uploadUrl;
        this.csrf        = config.csrf;
        this.questions   = config.questions;
        this.isMock      = config.isMock;
        this.maxRecord   = config.maxRecord || 120; // soniya

        this.currentQ        = 0;
        this.mediaRecorder   = null;
        this.audioChunks     = [];
        this.isRecording     = false;
        this.isPaused        = false;
        this.recordTime      = 0;
        this.recordTimerInt  = null;
        this.autoNextInt     = null;
        this.prepTimerInt    = null;
        this.prepTime        = 60;
        this.recognition     = null;
        this.transcriptText  = "";
    }

    /* ===== Tayyorgarlik timeri ===== */
    startPrepTimer() {
        clearInterval(this.prepTimerInt);
        this.prepTime = 60;
        const display = document.getElementById('prepTimerDisplay');
        const text    = document.getElementById('prepTimerText');
        if (display) display.style.display = 'block';
        if (text)    text.textContent = '01:00';

        this.prepTimerInt = setInterval(() => {
            this.prepTime--;
            if (text) {
                text.textContent = `00:${String(this.prepTime).padStart(2, '0')}`;
            }
            if (this.prepTime <= 0) {
                clearInterval(this.prepTimerInt);
                if (!this.isRecording) this.startRecording();
            }
        }, 1000);
    }

    /* ===== Yozishni boshlash ===== */
    async startRecording() {
        if (this.isRecording) return;

        clearInterval(this.prepTimerInt);
        const prepDisplay = document.getElementById('prepTimerDisplay');
        if (prepDisplay) prepDisplay.style.display = 'none';

        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            this.mediaRecorder = new MediaRecorder(stream);
            this.audioChunks   = [];

            this.mediaRecorder.ondataavailable = e => this.audioChunks.push(e.data);
            this.mediaRecorder.onstop = () => {
                stream.getTracks().forEach(t => t.stop());
                this.uploadAudio();
            };
            this.mediaRecorder.start();

            this.isRecording = true;
            this.isPaused    = false;
            this._showRecordingUI();

            // Web Speech API: Speech Recognition
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (SpeechRecognition) {
                this.recognition = new SpeechRecognition();
                this.recognition.continuous = true;
                this.recognition.interimResults = false;
                this.recognition.lang = 'en-US';
                this.transcriptText = "";

                this.recognition.onresult = (event) => {
                    for (let i = event.resultIndex; i < event.results.length; ++i) {
                        if (event.results[i].isFinal) {
                            this.transcriptText += event.results[i][0].transcript + ' ';
                        }
                    }
                };

                this.recognition.onerror = (event) => {
                    console.error("Speech recognition error:", event.error);
                };

                this.recognition.start();
            }

            if (this.recordTime === 0) {
                this.recordTimerInt = setInterval(() => {
                    if (!this.isPaused) {
                        this.recordTime++;
                        this._updateRecordTimer();
                        if (this.recordTime >= this.maxRecord) this.stopRecording();
                    }
                }, 1000);
            }
        } catch (e) {
            alert('Mikrofonga ruxsat bering! Brauzer sozlamalarini tekshiring.');
        }
    }

    /* ===== Pauza / Davom etish ===== */
    pauseRecording() {
        if (!this.mediaRecorder) return;

        const pauseBtn = document.getElementById('pauseRecordBtn');
        const statusEl = document.getElementById('recordStatus');

        if (this.mediaRecorder.state === 'recording') {
            this.mediaRecorder.pause();
            this.isPaused = true;
            if (pauseBtn) {
                pauseBtn.innerHTML = '<i class="bi bi-play-fill"></i> Davom etish';
                pauseBtn.classList.replace('btn-warning', 'btn-success');
            }
            if (statusEl) {
                statusEl.innerHTML = '<span class="text-warning"><i class="bi bi-pause-circle"></i> Pauza qilingan</span>';
            }
            if (this.recognition) {
                try { this.recognition.stop(); } catch(e) {}
            }
        } else if (this.mediaRecorder.state === 'paused') {
            this.mediaRecorder.resume();
            this.isPaused = false;
            if (pauseBtn) {
                pauseBtn.innerHTML = '<i class="bi bi-pause-fill"></i> Pauza';
                pauseBtn.classList.replace('btn-success', 'btn-warning');
            }
            if (statusEl) {
                statusEl.innerHTML = '<span class="text-danger"><i class="bi bi-record-circle"></i> Yozilmoqda...</span>';
            }
            if (this.recognition) {
                try { this.recognition.start(); } catch(e) {}
            }
        }
    }

    /* ===== To'xtatish ===== */
    stopRecording() {
        if (this.mediaRecorder &&
            (this.mediaRecorder.state === 'recording' || this.mediaRecorder.state === 'paused')) {
            this.mediaRecorder.stop();
            this.isRecording = false;
            this.isPaused    = false;
            clearInterval(this.recordTimerInt);

            if (this.recognition) {
                try { this.recognition.stop(); } catch(e) {}
            }

            const pauseBtn = document.getElementById('pauseRecordBtn');
            const stopBtn  = document.getElementById('stopRecordBtn');
            const statusEl = document.getElementById('recordStatus');

            if (pauseBtn) pauseBtn.style.display = 'none';
            if (stopBtn)  stopBtn.style.display  = 'none';
            if (statusEl) statusEl.textContent   = 'Yuklanmoqda...';
        }
    }

    /* ===== Audioni serverga yuklash ===== */
    async uploadAudio() {
        const q    = this.questions[this.currentQ];
        const blob = new Blob(this.audioChunks, { type: 'audio/webm' });
        const fd   = new FormData();

        fd.append('audio',         blob, `part${this.partNum}_q${this.currentQ + 1}.webm`);
        fd.append('question_id',   q.id || 0);
        fd.append('question_text', q.text);
        fd.append('part_type',     this.partNum);
        fd.append('duration',      this.recordTime);
        fd.append('transcript',    this.transcriptText.trim());

        const statusEl  = document.getElementById('recordStatus');
        const timerEl   = document.getElementById('recordTimer');
        const startBtn  = document.getElementById('startRecordBtn');

        try {
            const res = await fetch(this.uploadUrl, {
                method: 'POST',
                headers: { 'X-CSRFToken': this.csrf },
                body: fd
            });

            if (res.ok) {
                if (statusEl) {
                    statusEl.innerHTML = '✓ Saqlandi. <span style="color:var(--warning);">Keyingi savolga tayyorlaning...</span>';
                }
                if (timerEl) timerEl.style.display = 'none';
                this._startAutoNext();
            } else {
                const errText = await res.text();
                if (statusEl) {
                    statusEl.innerHTML = `<span class="text-danger">Xato: ${errText.substring(0, 100)}</span>`;
                }
                if (startBtn) startBtn.style.display = 'inline-block';
            }
        } catch (e) {
            if (statusEl) {
                statusEl.innerHTML = '<span class="text-danger">Internet yoki tarmoq xatosi!</span>';
            }
            if (startBtn) startBtn.style.display = 'inline-block';
        }
    }

    /* ===== Avtomatik keyingi savol (4 soniya) ===== */
    _startAutoNext() {
        const nextBtn = document.getElementById('nextBtn');
        if (!nextBtn) return;

        nextBtn.disabled = false;
        let delay = 4;
        nextBtn.innerHTML = `Keyingi (${delay}s) <i class="bi bi-arrow-right"></i>`;

        this.autoNextInt = setInterval(() => {
            delay--;
            if (delay > 0) {
                nextBtn.innerHTML = `Keyingi (${delay}s) <i class="bi bi-arrow-right"></i>`;
            } else {
                clearInterval(this.autoNextInt);
                this.nextQuestion();
            }
        }, 1000);
    }

    /* ===== Keyingi savol ===== */
    nextQuestion() {
        clearInterval(this.autoNextInt);
        this.currentQ++;

        if (this.currentQ >= this.questions.length) {
            this.finishPart();
            return;
        }
        this.showQuestion(this.currentQ);
    }

    /* ===== Part yakunlash ===== */
    finishPart() {
        if (this.isMock && this.partNum < 3) {
            window.location.href = `/session/${this.sessionId}/transition/${this.partNum + 1}/`;
        } else {
            window.location.href = `/session/${this.sessionId}/complete/`;
        }
    }

    /* ===== Savol ko'rsatish ===== */
    showQuestion(idx) {
        const q        = this.questions[idx];
        const textEl   = document.getElementById('questionText');
        const counterEl= document.getElementById('qCounter');
        const nextBtn  = document.getElementById('nextBtn');
        const skipBtn  = document.getElementById('skipBtn');

        if (textEl)    textEl.textContent   = q.text;
        if (counterEl) counterEl.textContent = idx + 1;

        if (nextBtn) {
            nextBtn.disabled  = true;
            nextBtn.innerHTML = 'Keyingi savol <i class="bi bi-arrow-right"></i>';
        }
        if (skipBtn) skipBtn.disabled = false;

        clearInterval(this.autoNextInt);
        this._resetControls();
        this.updateDots();
        this.startPrepTimer();
    }

    /* ===== Progress dots ===== */
    updateDots() {
        const container = document.getElementById('progressDots');
        if (!container) return;
        container.innerHTML = '';
        this.questions.forEach((_, i) => {
            const dot = document.createElement('div');
            dot.className = 'step-dot' +
                (i === this.currentQ ? ' active' : i < this.currentQ ? ' done' : '');
            container.appendChild(dot);
        });
    }

    /* ===== Ichki yordamchi funksiyalar ===== */
    _showRecordingUI() {
        const startBtn  = document.getElementById('startRecordBtn');
        const pauseBtn  = document.getElementById('pauseRecordBtn');
        const stopBtn   = document.getElementById('stopRecordBtn');
        const statusEl  = document.getElementById('recordStatus');
        const timerEl   = document.getElementById('recordTimer');

        if (startBtn) startBtn.style.display = 'none';
        if (pauseBtn) {
            pauseBtn.style.display = 'inline-block';
            pauseBtn.innerHTML     = '<i class="bi bi-pause-fill"></i> Pauza';
            pauseBtn.className     = 'btn btn-warning px-4';
        }
        if (stopBtn)  stopBtn.style.display  = 'inline-block';
        if (statusEl) statusEl.innerHTML     = '<span class="text-danger"><i class="bi bi-record-circle"></i> Yozilmoqda...</span>';
        if (timerEl)  timerEl.style.display  = 'block';
    }

    _resetControls() {
        const startBtn  = document.getElementById('startRecordBtn');
        const pauseBtn  = document.getElementById('pauseRecordBtn');
        const stopBtn   = document.getElementById('stopRecordBtn');
        const statusEl  = document.getElementById('recordStatus');
        const timerEl   = document.getElementById('recordTimer');

        if (startBtn) startBtn.style.display = 'inline-block';
        if (pauseBtn) {
            pauseBtn.style.display = 'none';
            pauseBtn.innerHTML     = '<i class="bi bi-pause-fill"></i> Pauza';
            pauseBtn.className     = 'btn btn-warning px-4';
        }
        if (stopBtn)  stopBtn.style.display   = 'none';
        if (statusEl) statusEl.textContent    = 'Javob berish uchun Boshlash ni bosing';
        if (timerEl) {
            timerEl.textContent   = '00:00';
            timerEl.style.display = 'none';
        }
        this.recordTime = 0;
        this.isPaused   = false;
    }

    _updateRecordTimer() {
        const el = document.getElementById('recordTimer');
        if (!el) return;
        const m = String(Math.floor(this.recordTime / 60)).padStart(2, '0');
        const s = String(this.recordTime % 60).padStart(2, '0');
        el.textContent = `${m}:${s}`;
    }
}
