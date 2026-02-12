function updateTimer() {
    fetch('/api/timer')
        .then(r => r.json())
        .then(data => {
            let ts = document.getElementById('timer');
            if (!ts) return; // Если на странице нет элемента таймера

            if (data.rem > 0) {
                let m = Math.floor(data.rem / 60);
                let s = data.rem % 60;
                ts.innerText = (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
            } else {
                ts.innerText = "ВРЕМЯ ВЫШЛО";
            }
        });
}

// Запускаем сразу и ставим интервал
document.addEventListener('DOMContentLoaded', () => {
    updateTimer();
    setInterval(updateTimer, 1000);
});