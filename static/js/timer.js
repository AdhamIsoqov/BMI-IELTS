/**
 * timer.js — SpeakPro Timer moduli
 * Part uchun umumiy vaqt boshqaruvi.
 */

class PartTimer {
    /**
     * @param {string} elementId   — DOM element id
     * @param {number} seconds     — boshlang'ich soniya
     * @param {Function} onWarning — ogohlantirish callbacki (60 soniya qolganda)
     * @param {Function} onDanger  — xavf callbacki (30 soniya qolganda)
     * @param {Function} onExpire  — tugash callbacki
     */
    constructor(elementId, seconds, { onWarning, onDanger, onExpire } = {}) {
        this.elementId  = elementId;
        this.timeLeft   = seconds;
        this.interval   = null;
        this.onWarning  = onWarning  || (() => {});
        this.onDanger   = onDanger   || (() => {});
        this.onExpire   = onExpire   || (() => {});
        this._warned    = false;
        this._dangered  = false;
        this._render();
    }

    start() {
        if (this.interval) return;
        this.interval = setInterval(() => this._tick(), 1000);
    }

    stop() {
        clearInterval(this.interval);
        this.interval = null;
    }

    reset(seconds) {
        this.stop();
        this.timeLeft  = seconds;
        this._warned   = false;
        this._dangered = false;
        const el = document.getElementById(this.elementId);
        if (el) el.classList.remove('warning', 'danger');
        this._render();
    }

    _tick() {
        this.timeLeft--;
        this._render();
        this._checkState();
        if (this.timeLeft <= 0) {
            this.stop();
            this.onExpire();
        }
    }

    _checkState() {
        const el = document.getElementById(this.elementId);
        if (!el) return;

        if (this.timeLeft <= 30 && !this._dangered) {
            this._dangered = true;
            el.classList.remove('warning');
            el.classList.add('danger');
            this.onDanger();
        } else if (this.timeLeft <= 60 && !this._warned) {
            this._warned = true;
            el.classList.add('warning');
            this.onWarning();
        }
    }

    _render() {
        const el = document.getElementById(this.elementId);
        if (!el) return;
        const m = String(Math.floor(this.timeLeft / 60)).padStart(2, '0');
        const s = String(Math.max(this.timeLeft, 0) % 60).padStart(2, '0');
        el.textContent = `${m}:${s}`;
    }

    get remaining() {
        return this.timeLeft;
    }
}


/**
 * CountdownTimer — oddiy sanash timeri (prep uchun)
 */
class CountdownTimer {
    constructor(elementId, seconds, onExpire) {
        this.elementId = elementId;
        this.timeLeft  = seconds;
        this.interval  = null;
        this.onExpire  = onExpire || (() => {});
        this._render();
    }

    start() {
        this.interval = setInterval(() => {
            this.timeLeft--;
            this._render();
            if (this.timeLeft <= 0) {
                clearInterval(this.interval);
                this.onExpire();
            }
        }, 1000);
    }

    stop() {
        clearInterval(this.interval);
    }

    _render() {
        const el = document.getElementById(this.elementId);
        if (!el) return;
        const m = String(Math.floor(this.timeLeft / 60)).padStart(2, '0');
        const s = String(Math.max(this.timeLeft, 0) % 60).padStart(2, '0');
        el.textContent = `${m}:${s}`;
    }
}
