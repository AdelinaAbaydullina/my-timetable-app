import app as schedule_app


def lesson_form(**overrides):
    data = {
        "day": "Вторник",
        "time": "11:00 - 12:30",
        "subject": "Физика",
        "teacher": "Петров П.П.",
    }
    data.update(overrides)
    return data


def test_login_page_get_succeeds(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "Вход в аккаунт".encode() in response.data


def test_missing_lesson_returns_404(authenticated_client):
    response = authenticated_client.get("/lessons/99999")
    assert response.status_code == 404
    assert "не найдены".encode() in response.data


def test_register_post_creates_user_and_starter_schedule(client, db):
    response = client.post("/register", data={
        "username": "new-user", "password": "password123"
    })
    assert response.status_code == 302

    created_user = db.execute(
        "SELECT id FROM users WHERE username=?", ("new-user",)
    ).fetchone()
    assert created_user is not None

    lesson_count = db.execute(
        "SELECT COUNT(*) FROM lessons WHERE user_id=?", (created_user["id"],)
    ).fetchone()[0]
    assert lesson_count == len(schedule_app.START_LESSONS)


def test_register_rejects_short_username(client, db):
    response = client.post("/register", data={
        "username": "ab", "password": "password123"
    })
    assert response.status_code == 200
    assert "минимум 3 символа".encode() in response.data
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2


def test_login_success_creates_user_session(client):
    response = client.post("/login", data={
        "username": "alice", "password": "TestPassword123"
    })
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    with client.session_transaction() as session:
        assert session["user_id"] == 1
        assert session["username"] == "alice"


def test_login_rejects_wrong_password(client):
    response = client.post("/login", data={
        "username": "alice", "password": "wrongpass"
    })
    assert response.status_code == 200
    assert "Неправильное имя пользователя или пароль".encode() in response.data
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_unauthenticated_user_is_redirected_from_protected_route(client):
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_user_cannot_view_another_users_lesson(authenticated_client):
    response = authenticated_client.get("/lessons/2")
    assert response.status_code == 403
    assert "Доступ запрещён".encode() in response.data


def test_add_lesson_post_persists_record(authenticated_client, db):
    response = authenticated_client.post("/lessons/add", data=lesson_form())
    assert response.status_code == 302
    row = db.execute(
        "SELECT day, subject FROM lessons WHERE user_id=? AND subject=?",
        (1, "Физика"),
    ).fetchone()
    assert row is not None
    assert row["day"] == "Вторник"


def test_add_lesson_rejects_invalid_form_without_database_change(
    authenticated_client, db
):
    response = authenticated_client.post(
        "/lessons/add", data=lesson_form(day="Воскресенье")
    )
    assert response.status_code == 200
    assert "Выберите день недели".encode() in response.data
    count = db.execute(
        "SELECT COUNT(*) FROM lessons WHERE user_id=?", (1,)
    ).fetchone()[0]
    assert count == 1


def test_edit_lesson_updates_database(authenticated_client, db):
    response = authenticated_client.post(
        f"/lessons/{1}/edit",
        data=lesson_form(subject="Алгебра"),
    )
    assert response.status_code == 302
    row = db.execute(
        "SELECT subject FROM lessons WHERE id=?", (1,)
    ).fetchone()
    assert row["subject"] == "Алгебра"


def test_delete_lesson_removes_record(authenticated_client, db):
    response = authenticated_client.post(
        f"/lessons/{1}/delete"
    )
    assert response.status_code == 302
    row = db.execute(
        "SELECT id FROM lessons WHERE id=?", (1,)
    ).fetchone()
    assert row is None


def test_index_search_returns_matching_lesson(authenticated_client):
    response = authenticated_client.get("/?search=Математика")
    assert response.status_code == 200
    assert "Математика".encode() in response.data
    assert "Иванов И.И.".encode() in response.data

