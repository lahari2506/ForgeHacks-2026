import os
import sys
import tempfile
from pathlib import Path

# Isolate tests from the developer's database, .env keys and the network.
os.environ.update(DATABASE_URL=f"sqlite:///{Path(tempfile.mkdtemp()).as_posix()}/test.db", ENABLE_NETWORK_CHECKS="false",
                  LLM_API_KEY="", LLM_MODEL="", GOOGLE_SAFE_BROWSING_API_KEY="", URLHAUS_AUTH_KEY="", SEED_DEMO_DATA="false")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.samples import SAMPLES


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def offline():
    return Settings(_env_file=None, enable_network_checks=False, llm_api_key="")


def sample(sample_id: str) -> dict:
    data = next(s for s in SAMPLES if s["id"] == sample_id)
    return {k: v for k, v in data.items() if k not in ("id", "title") and v}
