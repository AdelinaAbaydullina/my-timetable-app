import sqlite3
import pytest
from werkzeug.security import generate_password_hash

from app import create_app, get_db, init_db


@pytest.fixture(scope="session")
def password_hash():
    """Один хеш пароля переиспользуется во всех тестовых БД."""
    return generate_password_hash("TestPassword123")


@pytest.fixture
def app(tmp_path, password_hash):
    """Для каждого теста создаём отдельные БД и каталог файловых сессий."""
    application = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.sqlite3"),
        "SESSION_FILE_DIR": str(tmp_path / "sessions"),
        "SECRET_KEY": "only-for-local-tests",
    })
    with application.app_context():
        init_db()
        connection = get_db()
        connection.executemany(
            "INSERT INTO users (id, username, password_hash) VALUES (?, ?, ?)",
            [(1, "alice", password_hash), (2, "bob", password_hash)],
        )
        connection.executemany(
            "INSERT INTO teachers (id, user_id, name) VALUES (?, ?, ?)",
            [(1, 1, "Иванов И.И."), (2, 2, "Петров П.П.")],
        )
        connection.executemany(
            """INSERT INTO lessons
               (id, user_id, teacher_id, day, time, subject, created_at)
               VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            [
                (1, 1, 1, "Понедельник", "09:00 - 10:30", "Математика"),
                (2, 2, 2, "Среда", "10:00 - 11:30", "Физика"),
            ],
        )
        connection.commit()
    yield application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    """Соединение для проверки результата запросов после commit."""
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    yield connection
    connection.close()


@pytest.fixture
def authenticated_client(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": "TestPassword123"},
    )
    assert response.status_code == 302
    return client