from flask import Flask, render_template, request, redirect, url_for, session, \
    make_response, jsonify
from repository import VoteRepository
import time
import uuid

app = Flask(__name__)
repo = VoteRepository()
app.secret_key = 'super_secret_key_for_belgorod_dev'  # Нужно для работы сессий

# Глобальное состояние приложения (пока в памяти)
state = {
    "timer_end": 0,
    "timer_running": False,
    "admin_password": "admin123",
    "base_url": "http://127.0.0.1:5000"
}

# Инициализация проектов (только если база пуста)
if not repo.get_all_projects():
    repo.update_project(1, "Проект Альфа", "Описание первого проекта")
    repo.update_project(2, "Проект Бета", "Описание второго проекта")
    repo.update_project(3, "Проект Гамма", "Описание третьего проекта")


# --- Вспомогательные функции ---
def is_admin():
    return session.get('logged_in') == True


@app.before_request
def init_session():
    # Наш единственный "паспорт" в куках
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())


# --- ЭНДПОИНТ ГЛАВНАЯ (ИТОГИ) ---
@app.route('/')
def index():
    # Проверяем, голосовал ли уже этот пользователь
    voted = repo.has_voted(session.get('user_id'))

    # Считаем результаты
    results = repo.get_results()

    # Передаем 'voted' в шаблон
    return render_template('index.html',
                           results=results,
                           base_url=state["base_url"],
                           voted=voted)


# --- ЭНДПОИНТ ГОЛОСОВАНИЕ ---
@app.route('/vote', methods=['GET'])
def vote_page():
    # 1. Проверка времени (всегда первая)
    rem = state["timer_end"] - time.time()
    if not state["timer_running"] or rem <= 0:
        return render_template('message.html', title="Закрыто", msg="Время вышло.",
                               link_text="Просмотр результатов", link_url="/")

    # 2. Проверка через БД (вместо куки)
    if repo.has_voted(session['user_id']):
        return render_template('message.html', title="Вы уже голосовали",
                               msg="Ваш голос уже зафиксирован в системе!",
                               link_text="Просмотр результатов", link_url="/")

    projects = repo.get_all_projects()
    return render_template('vote.html', projects=projects)


# --- ЭНДПОИНТ АДМИНКА ---
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST' and 'login' in request.form:
        # Логин
        if request.form.get('password') == state["admin_password"]:
            session['logged_in'] = True
        return redirect(url_for('admin'))

    return render_template('admin.html', logged_in=is_admin(),
                           projects=repo.get_all_projects(), base_url=state["base_url"])


# --- API ---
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
    # Просто отдаем то, что посчитала БД
    return jsonify(repo.get_results())


@app.route('/api/vote', methods=['POST'])
def process_vote():
    # Повторная проверка времени (на случай, если юзер открыл форму и ждал час)
    if not state["timer_running"] or (state["timer_end"] - time.time() <= 0):
        return jsonify({"status": "error", "msg": "Время истекло"}), 403

    # Используем только user_id. БД сама разберется через UNIQUE
    voter_key = session['user_id']

    projects = repo.get_all_projects()
    votes_to_add = []

    for p_id in projects.keys():
        score = request.form.get(f"p{p_id}")
        if score:
            votes_to_add.append((p_id, int(score)))

    # Пишем в БД
    success = repo.add_vote(voter_key, votes_to_add)

    if success:
        return render_template('message.html', title="Успех!", msg="Голос принят!", link_text="Результаты",
                               link_url="/")
    else:
        return render_template('message.html', title="Ошибка", msg="Вы уже голосовали!", link_text="К результатам",
                               link_url="/")


# --- API ДЛЯ УПРАВЛЕНИЯ (ТОЛЬКО ДЛЯ АДМИНА) ---
# Запуск таймера
@app.route('/api/admin/timer', methods=['POST'])
def admin_timer():
    if not is_admin(): return "Forbidden", 403

    seconds = int(request.form.get('seconds', 300))
    state["timer_end"] = time.time() + seconds
    state["timer_running"] = True
    return redirect(url_for('admin'))


# Настройка названий
@app.route('/api/admin/projects', methods=['POST'])
def admin_projects():
    if not is_admin(): return "Forbidden", 403

    # Обновляем URL
    state["base_url"] = request.form.get('base_url', state["base_url"])

    # Обновляем проекты
    projects = repo.get_all_projects()
    for p_id in projects.keys():
        new_name = request.form.get(f"name_{p_id}")
        if new_name:
            repo.update_project(p_id, new_name, "")

    return redirect(url_for('admin'))


@app.route('/api/admin/reset', methods=['POST'])
def admin_reset():
    if not is_admin(): return "Forbidden", 403

    repo.reset_votes()  # Очищает таблицы votes и voters
    state["timer_running"] = False
    state["timer_end"] = 0
    return redirect(url_for('admin'))


@app.errorhandler(404)
def page_not_found(e):
    # Проверяем куку прямо здесь, чтобы знать, что советовать
    voted = repo.has_voted(session.get('user_id'))
    return render_template('404.html', voted=voted), 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
