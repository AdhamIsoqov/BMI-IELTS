/**
 * session.js — SpeakPro Session oqimini boshqarish
 * Part 1 va Part 3 uchun umumiy initialization.
 *
 * Sahifada window.SESSION_CONFIG = { sessionId, partNum, uploadUrl, csrf, questions, isMock }
 * bo'lishi kerak. recorder.js va timer.js yuklanganidan keyin chaqiriladi.
 */

document.addEventListener('DOMContentLoaded', () => {
    const cfg = window.SESSION_CONFIG;
    if (!cfg) {
        console.error('SESSION_CONFIG topilmadi!');
        return;
    }

    // --- Recorder ---
    const recorder = new SpeakRecorder(cfg);
    window._recorder = recorder; // debug uchun

    // --- Part timeri ---
    const partDuration = cfg.partDuration || 300; // 5 daqiqa default
    const partTimer = new PartTimer('partTimer', partDuration, {
        onWarning: () => {},
        onDanger:  () => {},
        onExpire:  () => recorder.finishPart(),
    });
    partTimer.start();

    // --- Birinchi savolni ko'rsatish ---
    recorder.showQuestion(0);

    // --- Global tugmalar uchun wrapper funksiyalar ---
    window.startRecording  = ()  => recorder.startRecording();
    window.pauseRecording  = ()  => recorder.pauseRecording();
    window.stopRecording   = ()  => recorder.stopRecording();
    window.nextQuestion    = ()  => {
        // partTimer.remaining ni tekshirib o'tamiz
        if (partTimer.remaining <= 0) {
            recorder.finishPart();
        } else {
            recorder.nextQuestion();
        }
    };
    window.skipQuestion    = ()  => recorder.nextQuestion();
});
