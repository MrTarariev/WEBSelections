import sqlite3
import os


class VoteRepository:
    def __init__(self, db_path="system.db"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        # Используем Row, чтобы получать данные как словари, а не кортежи
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            # 1. Проекты
            conn.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT
                )
            """)
            # 2. Лог уникальных посетителей
            conn.execute("""
                CREATE TABLE IF NOT EXISTS voters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    voter_hash TEXT UNIQUE NOT NULL,
                    voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # 3. Сами голоса
            conn.execute("""
                CREATE TABLE IF NOT EXISTS votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER,
                    score INTEGER,
                    voter_id INTEGER,
                    FOREIGN KEY (project_id) REFERENCES projects (id),
                    FOREIGN KEY (voter_id) REFERENCES voters (id)
                )
            """)
            conn.commit()

    # --- Методы для Проектов ---
    def get_all_projects(self):
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM projects").fetchall()
            # Возвращаем словарь, где ключ - ID, а значение - еще один словарь с данными
            return {row['id']: {"name": row['name'], "description": row['description']} for row in rows}

    def update_project(self, p_id, name, description=""):
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO projects (id, name, description) 
                VALUES (?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET name=excluded.name, description=excluded.description
            """, (p_id, name, description))
            conn.commit()

    # --- Методы для Голосования ---
    def add_vote(self, voter_id, votes):
        """
        voter_id: уникальная строка из сессии пользователя
        votes: список кортежей [(project_id, score), ...]
        """
        try:
            with self._get_connection() as conn:
                # 1. Пытаемся зафиксировать избирателя.
                # Если такой voter_id уже есть, UNIQUE constraint выкинет исключение.
                conn.execute("INSERT INTO voters (voter_hash) VALUES (?)", (voter_id,))

                # 2. Добавляем сами голоса
                for project_id, score in votes:
                    conn.execute(
                        "INSERT INTO votes (project_id, score, voter_id) VALUES (?, ?, ?)",
                        (project_id, score, voter_id)
                    )
                return True
        except sqlite3.IntegrityError:
            # Сюда попадем, если voter_id уже есть в базе
            return False

    def has_voted(self, voter_id):
        """Проверяет, существует ли voter_id в таблице voters"""
        with self._get_connection() as conn:
            cur = conn.execute("SELECT 1 FROM voters WHERE voter_hash = ?", (voter_id,))
            return cur.fetchone() is not None

    def get_results(self):
        with self._get_connection() as conn:
            query = """
                SELECT p.id, p.name, AVG(v.score) as avg_score, COUNT(v.id) as total_votes
                FROM projects p
                LEFT JOIN votes v ON p.id = v.project_id
                GROUP BY p.id
            """
            rows = conn.execute(query).fetchall()
            return {
                row['id']: {
                    "name": row['name'],
                    "avg": round(row['avg_score'] or 0, 2),  # Было "score", стало "avg"
                    "count": row['total_votes']
                } for row in rows
            }

    # --- Сброс ---
    def reset_votes(self):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM votes")
            conn.execute("DELETE FROM voters")
            conn.commit()
