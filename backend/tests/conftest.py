import os
import pytest
from fastapi.testclient import TestClient

os.environ["TESTING"] = "true"
os.environ["SEED_DEMO_DATA"] = "true"
os.environ["ENABLE_LOCAL_EMBEDDINGS"] = "false"
os.environ["DATABASE_URL"] = "sqlite:///./test_career_copilot.db"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.database.base import Base  # noqa: E402
from app.database.init_db import init_db  # noqa: E402
from app.database.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    if os.path.exists("test_career_copilot.db"):
        os.remove("test_career_copilot.db")
    Base.metadata.drop_all(bind=engine)
    init_db()
    yield
    engine.dispose()
    if os.path.exists("test_career_copilot.db"):
        try:
            os.remove("test_career_copilot.db")
        except PermissionError:
            pass


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
