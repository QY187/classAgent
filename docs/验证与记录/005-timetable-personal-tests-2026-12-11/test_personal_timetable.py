"""软件工程职业实践个人工具使用任务：课表接口自动化测试。

本文件为本次报告单独编写，测试数据、输入组合与断言在此定义；
被测对象直接导入 ClassAgent 的课表接口及服务，不导入项目 tests。
"""
from datetime import date
import io
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.db import Base, get_db
from app.core.deps import get_current_user
from app.modules.timetable.controller import router
from app.modules.timetable.service import week_view
from app.shared.models import Course, User


@pytest.fixture
def practice():
    """每项用例重新准备两名用户、两门课程及一个20周学期。"""
    database = create_engine(
        "sqlite://", poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(database, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(database)
    with Session(database) as session:
        session.add_all([
            User(id="fxy-user", username="fxy-practice", password_hash="test-only"),
            User(id="guest-user", username="guest-practice", password_hash="test-only"),
        ])
        session.flush()
        session.add_all([
            Course(id="practice-course", owner_id="fxy-user", name="软件工程职业实践"),
            Course(id="guest-course", owner_id="guest-user", name="其他账号课程"),
        ])
        session.commit()

    application = FastAPI()
    application.include_router(router)
    identity = {"username": "fxy-practice"}

    def test_database():
        with Session(database) as session:
            yield session

    application.dependency_overrides[get_db] = test_database
    application.dependency_overrides[get_current_user] = lambda: identity["username"]
    with TestClient(application) as client:
        response = client.post("/timetable/semesters", json={
            "name": "个人实践测试学期", "start_date": "2026-09-02", "week_count": 20,
        })
        assert response.status_code == 201, response.text
        semester_id = response.json()["id"]
        yield SimpleNamespace(
            client=client, engine=database, identity=identity,
            semester_id=semester_id,
            semester_url=f"/timetable/semesters/{semester_id}",
            entries_url=f"/timetable/semesters/{semester_id}/entries",
        )
    application.dependency_overrides.clear()
    database.dispose()


def lesson(**changes):
    """本次个人测试采用周四第3～4小节、1～20周作为基准输入。"""
    return {
        "title": "软件工程职业实践", "course_id": "practice-course",
        "weekday": 4, "start_period": 3, "end_period": 4,
        "start_week": 1, "end_week": 20,
        "teacher": "实践教师", "room": "实践楼201", **changes,
    }


@pytest.mark.parametrize("today,week,status", [
    (date(2026, 9, 1), 1, "before"),
    (date(2026, 9, 2), 1, "current"),
    (date(2026, 9, 8), 1, "current"),
    (date(2026, 9, 9), 2, "current"),
    (date(2027, 2, 1), 20, "after"),
], ids=["before-start", "first-day", "seventh-day", "second-week", "after-end"])
def test_calendar_boundary(practice, today, week, status):
    with Session(practice.engine) as session:
        result = week_view(session, "fxy-practice", practice.semester_id, today=today)
    assert (result["week"], result["status"]) == (week, status)
    # 非周一开学时，一周仍从学期起始日期开始计算。
    assert result["days"][0].weekday() == 2
    assert practice.client.get("/timetable/week", params={
        "semester_id": practice.semester_id, "week": 21,
    }).status_code == 422


def test_odd_even_lifecycle(practice):
    odd = practice.client.post(practice.entries_url, json=lesson(week_pattern="odd"))
    even = practice.client.post(practice.entries_url, json=lesson(title="双周实践", week_pattern="even"))
    assert (odd.status_code, even.status_code) == (201, 201)
    assert practice.client.post(practice.entries_url, json=lesson()).status_code == 409
    for week, expected in [(1, "软件工程职业实践"), (2, "双周实践")]:
        response = practice.client.get("/timetable/week", params={"semester_id": practice.semester_id, "week": week})
        assert [entry["title"] for entry in response.json()["entries"]] == [expected]
    saved_id = odd.json()["id"]
    updated = practice.client.put(f"{practice.entries_url}/{saved_id}", json=lesson(week_pattern="odd", room="实践楼305"))
    assert updated.status_code == 200 and updated.json()["room"] == "实践楼305"
    assert practice.client.delete(f"{practice.entries_url}/{saved_id}").status_code == 204
    assert [entry["id"] for entry in practice.client.get(practice.entries_url).json()] == [even.json()["id"]]


def test_shared_period_endpoint_conflict(practice):
    assert practice.client.post(practice.entries_url, json=lesson(start_period=2, end_period=4)).status_code == 201
    collision = practice.client.post(practice.entries_url, json=lesson(title="端点相交课程", start_period=4, end_period=5))
    assert collision.status_code == 409
    assert len(practice.client.get(practice.entries_url).json()) == 1


def test_disjoint_weeks_can_share_periods(practice):
    assert practice.client.post(practice.entries_url, json=lesson(start_week=1, end_week=6)).status_code == 201
    assert practice.client.post(practice.entries_url, json=lesson(title="后半段实践", start_week=7, end_week=12)).status_code == 201
    assert len(practice.client.get(practice.entries_url).json()) == 2


def test_other_account_cannot_use_schedule(practice):
    owned = practice.client.post(practice.entries_url, json=lesson()).json()
    practice.identity["username"] = "guest-practice"
    assert practice.client.get(practice.entries_url).status_code == 404
    assert practice.client.post(practice.entries_url, json=lesson(course_id=None)).status_code == 404
    assert practice.client.put(f"{practice.entries_url}/{owned['id']}", json=lesson()).status_code == 404
    assert practice.client.delete(f"{practice.entries_url}/{owned['id']}").status_code == 404
    practice.identity["username"] = "fxy-practice"
    assert [entry["id"] for entry in practice.client.get(practice.entries_url).json()] == [owned["id"]]


def test_foreign_course_is_rejected(practice):
    assert practice.client.post(practice.entries_url, json=lesson(course_id="guest-course")).status_code == 404
    assert practice.client.get(practice.entries_url).json() == []


def test_deleted_entry_cannot_be_changed(practice):
    saved = practice.client.post(practice.entries_url, json=lesson()).json()
    resource = f"{practice.entries_url}/{saved['id']}"
    assert practice.client.delete(resource).status_code == 204
    assert practice.client.put(resource, json=lesson()).status_code == 404
    assert practice.client.delete(resource).status_code == 404


@pytest.mark.parametrize("change", [
    {"weekday": 8}, {"title": "   "}, {"start_week": 9, "end_week": 8},
    {"end_period": 14}, {"end_week": 21},
    {"start_week": 2, "end_week": 2, "week_pattern": "odd"},
    {"color": "orange"}, {"end_period": 1},
], ids=["weekday-8", "blank-title", "reversed-weeks", "period-overflow",
        "week-overflow", "empty-odd-weeks", "invalid-color", "reversed-periods"])
def test_invalid_entry_leaves_no_data(practice, change):
    result = practice.client.post(practice.entries_url, json=lesson(**change))
    assert result.status_code == 422
    assert practice.client.get(practice.entries_url).json() == []


def test_overlapping_period_settings_are_rejected(practice):
    result = practice.client.put(practice.semester_url, json={
        "name": "个人实践测试学期", "start_date": "2026-09-02", "week_count": 20,
        "periods": [{"start": "10:00", "end": "10:50"}, {"start": "10:30", "end": "11:20"}],
    })
    assert result.status_code == 422


def test_csv_preview_then_confirm(practice):
    csv_data = ("课程名称,星期,节次,周次,教师,教室\n"
                "软件工程职业实践,周四,3-4,2-10周(双),实践教师,实践楼201\n").encode("utf-8-sig")
    result = practice.client.post(practice.semester_url + "/import/preview", files={
        "file": ("个人实践课表.csv", io.BytesIO(csv_data), "text/csv"),
    })
    assert result.status_code == 200, result.text
    entries = [row["entry"] for row in result.json()["candidates"]]
    assert len(entries) == 1
    item = entries[0]
    assert (item["title"], item["weekday"], item["start_period"], item["end_period"]) == ("软件工程职业实践", 4, 3, 4)
    assert (item["start_week"], item["end_week"], item["week_pattern"]) == (2, 10, "even")
    assert practice.client.get(practice.entries_url).json() == []
    confirmation = practice.client.post(practice.semester_url + "/import", json={"entries": entries})
    assert confirmation.status_code == 200 and confirmation.json() == {"added": 1, "skipped": 0}
    assert len(practice.client.get(practice.entries_url).json()) == 1


def test_repeat_import_is_skipped(practice):
    payload = {"entries": [lesson()]}
    endpoint = practice.semester_url + "/import"
    assert practice.client.post(endpoint, json=payload).json() == {"added": 1, "skipped": 0}
    assert practice.client.post(endpoint, json=payload).json() == {"added": 0, "skipped": 1}
    assert len(practice.client.get(practice.entries_url).json()) == 1


def test_batch_conflict_rolls_back_all_new_entries(practice):
    assert practice.client.post(practice.entries_url, json=lesson()).status_code == 201
    original = practice.client.get(practice.entries_url).json()
    payload = {"entries": [lesson(title="周五新课程", weekday=5), lesson(title="周四冲突课程")]}
    result = practice.client.post(practice.semester_url + "/import", json=payload)
    assert result.status_code == 409 and "本次未导入任何课程" in result.json()["detail"]
    assert practice.client.get(practice.entries_url).json() == original
