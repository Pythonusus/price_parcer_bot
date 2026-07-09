from fastapi.testclient import TestClient

from app.api import app
from app.db.session import get_db

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status_code"] == 200
    assert response.json()["message"] == f"{app.title} is up and running"


def test_provider_page_updates_returns_city_errors_without_500(monkeypatch):
    async def fake_check_updates():
        return {
            "Архангельск": {
                "url": "https://archangelsk.rt.ru/b2b/events",
                "provider": "Ростелеком",
                "city": "Архангельск",
                "parse_date": None,
                "parse_status": "error",
                "posts": [],
                "errors": [
                    {
                        "code": "target_site_unavailable",
                        "message": (
                            "Запрашиваемый сайт недоступен. "
                            "Попробуйте позже или обратитесь к "
                            "разработчику данного сервиса."
                        ),
                    }
                ],
            }
        }

    monkeypatch.setattr("app.api.check_updates", fake_check_updates)

    response = client.post("/api/provider_page_updates")
    assert response.status_code == 200
    assert response.json()["Архангельск"]["errors"] == [
        {
            "code": "target_site_unavailable",
            "message": (
                "Запрашиваемый сайт недоступен. "
                "Попробуйте позже или обратитесь к "
                "разработчику данного сервиса."
            ),
        }
    ]


def test_delete_all_posts_returns_deleted_count(monkeypatch):
    async def fake_delete_all_provider_page_posts(_db):
        return 12

    async def override_get_db():
        yield object()

    monkeypatch.setattr(
        "app.api.delete_all_provider_page_posts",
        fake_delete_all_provider_page_posts,
    )
    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.delete("/api/posts")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "status_code": 200,
        "message": "All posts deleted",
        "deleted_count": 12,
    }
