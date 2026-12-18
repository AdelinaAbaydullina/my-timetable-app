import pytest
from app import validate, DAYS


def test_validate_accepts_complete_lesson():
    assert validate("Понедельник", "09:00 - 10:30", "Математика", "Иванов") == []


@pytest.mark.parametrize("day", ["Воскресенье", "", "Monday"])
def test_validate_rejects_day_outside_weekday_list(day):
    errors = validate(day, "09:00", "Математика", "Иванов")
    assert "Выберите день недели из списка." in errors


@pytest.mark.parametrize(
    "time,subject,teacher,expected",
    [
        ("", "Математика", "Иванов", "Укажите время занятия."),
        ("09:00", "", "Иванов", "Укажите название предмета."),
        ("09:00", "Математика", "", "Укажите преподавателя."),
    ],
)
def test_validate_rejects_missing_required_fields(time, subject, teacher, expected):
    assert expected in validate("Понедельник", time, subject, teacher)


def test_validate_accepts_subject_at_maximum_length():
    assert validate("Понедельник", "09:00", "А" * 200, "Иванов") == []


def test_validate_rejects_subject_over_maximum_length():
    errors = validate("Понедельник", "09:00", "А" * 201, "Иванов")
    assert "Название предмета должно быть не длиннее 200 символов." in errors


def test_validate_rejects_teacher_over_maximum_length():
    errors = validate("Понедельник", "09:00", "Математика", "И" * 101)
    assert "Имя преподавателя должно быть не длиннее 100 символов." in errors
