/**
 * dashboard.js — SpeakPro Dashboard grafik moduli
 * Chart.js kutubxonasi yuklangan bo'lishi kerak.
 * Sahifada window.CHART_DATA = [...] ro'yxati bo'lishi kerak.
 */

document.addEventListener('DOMContentLoaded', () => {
    const canvas = document.getElementById('progressChart');
    if (!canvas) return;

    const chartData = window.CHART_DATA || [];
    if (chartData.length === 0) {
        // Ma'lumot yo'q — placeholder ko'rsatish
        const parent = canvas.parentElement;
        canvas.style.display = 'none';
        const msg = document.createElement('div');
        msg.className = 'text-center text-secondary py-5';
        msg.innerHTML = '<i class="bi bi-bar-chart" style="font-size:2.5rem;opacity:.3;"></i><p class="mt-2 small">Hali natija yo\'q. Birinchi mashqni bajaring!</p>';
        parent.appendChild(msg);
        return;
    }

    const ctx = canvas.getContext('2d');

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: chartData.map((_, i) => `#${i + 1}`),
            datasets: [{
                label: 'Band Score',
                data: chartData,
                borderColor: '#6c63ff',
                backgroundColor: 'rgba(108, 99, 255, 0.08)',
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#6c63ff',
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointRadius: 5,
                pointHoverRadius: 7,
            }]
        },
        options: {
            responsive: true,
            animation: {
                duration: 1000,
                easing: 'easeInOutQuart',
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(26, 26, 62, 0.95)',
                    borderColor: 'rgba(108, 99, 255, 0.3)',
                    borderWidth: 1,
                    titleColor: '#e8e8f0',
                    bodyColor: '#9999bb',
                    callbacks: {
                        label: ctx => `Band: ${ctx.parsed.y}`,
                    }
                }
            },
            scales: {
                y: {
                    min: 0,
                    max: 9,
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: {
                        color: '#9999bb',
                        stepSize: 1,
                        callback: val => val === 0 ? '' : val,
                    }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#9999bb' }
                }
            }
        }
    });
});
