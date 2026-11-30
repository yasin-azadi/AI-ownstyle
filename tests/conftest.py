import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        llm_provider="mock",
        database_path=str(tmp_path / "test.db"),
        outfit_count=3,
    )


@pytest.fixture
def client(settings):
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def valid_profile() -> dict:
    return {
        "age": 27,
        "gender": "female",
        "height_cm": 168,
        "weight_kg": 60,
        "body_type": "average",
        "skin_undertone": "warm",
        "occasion": "work",
        "season": "autumn",
        "style_preference": "smart_casual",
        "budget": "medium",
        "favorite_colors": ["olive", "cream"],
        "notes": "I walk to work.",
    }
