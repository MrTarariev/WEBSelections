function updateStats() {
    fetch('/api/results')
        .then(r => r.json())
        .then(data => {
            for (let pid in data) {
                // Обновляем наименования
                let nameEl = document.getElementById(`name-${pid}`);
                if (nameEl) {
                    nameEl.innerText = data[pid].name;
                }

                // Обновляем средний балл
                let scoreEl = document.getElementById(`avg-${pid}`);
                if (scoreEl) {
                    scoreEl.innerText = data[pid].avg;
                }

                // Обновляем количество проголосовавших
                let countEl = document.getElementById(`count-${pid}`);
                if (countEl) {
                    countEl.innerText = `Голосов: ${data[pid].count}`;
                }
            }
        })
        .catch(err => console.error("Ошибка обновления статистики:", err));
}

document.addEventListener('DOMContentLoaded', () => {
    updateStats();
    // 5 секунд — оптимально, чтобы не спамить сервер в Белгороде при слабом пинге
    setInterval(updateStats, 5000);
});