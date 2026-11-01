from pathlib import Path


def test_development_compose_mounts_source_and_uses_runserver():
    compose_dev = Path(__file__).resolve().parents[3] / "compose.dev.yaml"
    configuration = compose_dev.read_text()

    assert "- ./src:/app/src" in configuration
    assert "- runserver" in configuration
