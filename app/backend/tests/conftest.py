from pathlib import Path

import boto3
import pytest
from botocore.stub import Stubber
from fastapi.testclient import TestClient

from sommelier_api.assistant import Assistant
from sommelier_api.catalog import Catalog
from sommelier_api.config import Settings
from sommelier_api.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[3]
KB_DIR = REPO_ROOT / "knowledge-base"


@pytest.fixture(scope="session")
def catalog() -> Catalog:
    return Catalog.load(KB_DIR)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        kb_dir=KB_DIR,
        knowledge_base_id="KBTEST1234",
        generation_model_arn="arn:aws:bedrock:eu-west-1:123456789012:inference-profile/eu.amazon.nova-2-lite-v1:0",
        chat_rate_limit_per_minute=10,
    )


@pytest.fixture
def bedrock_client():
    client = boto3.client(
        "bedrock-agent-runtime",
        region_name="eu-west-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",  # noqa: S106 - credenciales falsas para el Stubber
    )
    with Stubber(client) as stubber:
        yield client, stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def llm_client():
    client = boto3.client(
        "bedrock-runtime",
        region_name="eu-west-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",  # noqa: S106 - credenciales falsas para el Stubber
    )
    with Stubber(client) as stubber:
        yield client, stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def make_client(settings, catalog):
    def _make(settings_override: Settings | None = None, bedrock=None, llm=None) -> TestClient:
        s = settings_override or settings
        assistant = Assistant(s, catalog, client=bedrock, llm_client=llm)
        app = create_app(settings=s, catalog=catalog, assistant=assistant)
        return TestClient(app)

    return _make
