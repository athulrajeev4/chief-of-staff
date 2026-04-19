import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


@pytest.fixture
def sample_vtt_path():
    return FIXTURES_DIR / "sample.vtt"


@pytest.fixture
def sample_vtt_text(sample_vtt_path):
    return sample_vtt_path.read_text()


@pytest.fixture
def sample_jira_path():
    return FIXTURES_DIR / "sample_jira.json"


@pytest.fixture
def sample_jira_data(sample_jira_path):
    return json.loads(sample_jira_path.read_text())


@pytest.fixture
def sample_jira_webhook_path():
    return FIXTURES_DIR / "sample_jira_webhook.json"


@pytest.fixture
def sample_jira_webhook_payload(sample_jira_webhook_path):
    return json.loads(sample_jira_webhook_path.read_text())


@pytest.fixture
def tmp_memory_dir(tmp_path):
    """Create a temporary memory directory structure for testing."""
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "people").mkdir()
    (memory / "projects").mkdir()
    (memory / "briefs").mkdir()
    (memory / "kaizen").mkdir()
    return memory
