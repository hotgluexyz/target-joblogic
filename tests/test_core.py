"""Tests for target-joblogic."""

from target_joblogic.target import TargetJoblogic

SAMPLE_CONFIG = {
    "client_id": "placeholder",
    "client_secret": "placeholder",
    "tenant_id": "00000000-0000-0000-0000-000000000000",
}


def test_target_accepts_minimal_config():
    target = TargetJoblogic(config=SAMPLE_CONFIG)
    assert target.config["api_url"] == "https://staging-api.joblogic.com"
