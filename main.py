from flask import Flask, render_template, request, redirect, url_for, session, make_response, jsonify
import time

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_belgorod_dev'  # Нужно для работы сессий

# Глобальное состояние приложения (пока в памяти)
state = {
    "projects": {1: "Проект Альфа", 2: "Проект Бета", 3: "Проект Гамма"},
    "votes": {1: [], 2: [], 3: []},
    "timer_end": 0,
    "timer_running": False,
    "admin_password": "admin123",
    "base_url": "http://127.0.0.1:5000"  # Значение по умолчанию
}


# --- Вспомогательные функции ---
def is_admin():
    return session.get('logged_in') == True


# --- ЭНДПОИНТ 1: ГЛАВНАЯ (ИТОГИ) ---
@app.route('/')
def index():
    results = {}
    for id, scores in state["votes"].items():
        avg = round(sum(scores) / len(scores), 2) if scores else 0
        results[id] = {"name": state["projects"][id], "avg": avg, "count": len(scores)}

    return render_template('index.html', results=results, base_url=state["base_url"])


# --- ЭНДПОИНТ 2: API ТАЙМЕРА (Для JS) ---
@app.route('/api/timer')
def get_timer():
    if not state["timer_running"]:
        return {"rem": 0}
    rem = int(state["timer_end"] - time.time())
    if rem <= 0:
        state["timer_running"] = False
        return {"rem": 0}
    return {"rem": rem}


@app.route('/api/results')
def get_results():
    results = {}
    for pid, scores in state["votes"].items():
        avg = round(sum(scores) / len(scores), 1) if scores else 0
        results[pid] = {
            "avg": avg,
            "count": len(scores)
        }
    return jsonify(results)


# --- ЭНДПОИНТ 3: ГОЛОСОВАНИЕ ---
@app.route('/vote', methods=['GET', 'POST'])
def vote():
    # 1. Проверка времени
    rem = state["timer_end"] - time.time()
    if not state["timer_running"] or rem <= 0:
        return render_template('message.html',
                               title="Голосование закрыто",
                               msg="Увы, время вышло или еще не началось.",
                               link_text="На главную", link_url="/")

    # 2. Проверка куки
    if request.cookies.get('voted') == 'true':
        return render_template('message.html',
                               title="Вы уже в деле!",
                               msg="Ваш голос уже был учтен ранее. Спасибо за участие!",
                               link_text="Посмотреть результаты", link_url="/")

    if request.method == 'POST':
        for id in state["projects"].keys():
            score = request.form.get(f'p{id}')
            if score: state["votes"][id].append(int(score))

        resp = make_response(render_template('message.html',
                                             title="Успех!",
                                             msg="Ваш голос успешно зафиксирован.",
                                             link_text="К результатам", link_url="/"))
        # Находим, сколько секунд осталось до конца таймера
        time_left = int(state["timer_end"] - time.time())

        # Если время почему-то отрицательное (хотя проверка выше есть),
        # ставим хотя бы 1 секунду, чтобы кука создалась
        cookie_life = max(time_left + 20, 1)

        resp.set_cookie('voted', 'true', max_age=cookie_life)
        return resp

    return render_template('vote.html', projects=state["projects"])


# --- ЭНДПОИНТ 4: АДМИНКА ---
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        # Логин
        if 'login' in request.form:
            if request.form.get('password') == state["admin_password"]:
                session['logged_in'] = True
            return redirect(url_for('admin'))

        if is_admin():
            # Настройка названий
            if 'update_names' in request.form:
                for id in state["projects"].keys():
                    state["projects"][id] = request.form.get(f'name_{id}')
                # Добавляем сохранение URL
                state["base_url"] = request.form.get('base_url', state["base_url"])

            # Запуск таймера
            if 'start_timer' in request.form:
                seconds = int(request.form.get('seconds', 300))
                state["timer_end"] = time.time() + seconds
                state["timer_running"] = True

            # Сброс данных
            if 'reset_all' in request.form:
                for id in state["votes"]: state["votes"][id] = []
                state["timer_running"] = False
                state["timer_end"] = 0

            return redirect(url_for('admin'))

    if not is_admin():
        return render_template('admin.html', logged_in=False)

    return render_template('admin.html', logged_in=True, projects=state["projects"], base_url=state["base_url"])


@app.errorhandler(404)
def page_not_found(e):
    # Проверяем куку прямо здесь, чтобы знать, что советовать
    voted = request.cookies.get('voted') == 'true'
    return render_template('404.html', voted=voted), 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
