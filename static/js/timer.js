let targetTimestamp = 0;
let serverOffset = 0;
let isRunning = false;

function syncTimer() {
    fetch('/api/timer')
        .then(r => r.json())
        .then(data => {
            targetTimestamp = data.end;
            isRunning = data.running;
            // Вычисляем разницу между временем сервера и временем клиента
            serverOffset = data.now - (Date.now() / 1000);
            renderTime(); // Сразу отрисовываем после синхронизации
        })
        .catch(err => console.error("Sync error:", err));
}

function renderTime() {
    const ts = document.getElementById('timer');
    if (!ts) return;

    if (!isRunning || targetTimestamp === 0) {
        ts.innerText = "ОЖИДАНИЕ";
        return;
    }

    // Текущее время клиента с учетом поправки сервера
    const correctedNow = (Date.now() / 1000) + serverOffset;
    const rem = Math.floor(targetTimestamp - correctedNow);

    if (rem <= 0) {
        ts.innerText = "ВРЕМЯ ВЫШЛО";
    } else {
        const m = Math.floor(rem / 60);
        const s = rem % 60;
        ts.innerText = (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    syncTimer(); // Первая синхронизация

    // 1. Локальный тик — очень дешево, только математика в браузере
    setInterval(renderTime, 1000);

    // 2. Синхронизация с сервером — раз в 10 секунд, бережем туннель
    setInterval(syncTimer, 20000);
});