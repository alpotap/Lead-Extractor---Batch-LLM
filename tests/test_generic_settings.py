import json

from services import storage


def test_settings_migrate_legacy_ollama_fields_to_generic_api_fields(tmp_path, monkeypatch):
    settings_path = tmp_path / "settings.json"
    secrets_path = tmp_path / "secrets.json"
    settings_path.write_text(json.dumps({"ollama_url": "https://api.example.com/v1"}), encoding="utf-8")
    secrets_path.write_text(json.dumps({"ollama_api_key": "secret"}), encoding="utf-8")
    monkeypatch.setattr(storage, "SETTINGS_PATH", settings_path)
    monkeypatch.setattr(storage, "SECRETS_PATH", secrets_path)

    settings = storage.load_settings()
    assert settings["api_url"] == "https://api.example.com/v1"
    assert settings["ollama_url"] == settings["api_url"]
    assert settings["api_key"] == "secret"

    settings["api_url"] = "https://new.example.com/v1"
    settings["ollama_url"] = settings["api_url"]
    storage.save_settings(settings)
    saved = json.loads(settings_path.read_text(encoding="utf-8"))
    assert saved["api_url"] == "https://new.example.com/v1"
    assert "ollama_url" not in saved
    assert "api_key" not in saved and "ollama_api_key" not in saved


def test_env_vars_override_api_key_and_data_path_for_hosted_deployments(tmp_path, monkeypatch):
    """A container typically has no writable place to keep config/secrets.json meaningfully
    persistent, and the data volume is usually mounted somewhere the platform chooses -- both
    need to be settable via environment variables set through the host's own dashboard/CLI."""
    settings_path = tmp_path / "settings.json"
    secrets_path = tmp_path / "secrets.json"
    secrets_path.write_text(json.dumps({"api_key": "from-file"}), encoding="utf-8")
    monkeypatch.setattr(storage, "SETTINGS_PATH", settings_path)
    monkeypatch.setattr(storage, "SECRETS_PATH", secrets_path)

    # With no env vars set, the file-based values still apply.
    monkeypatch.delenv("LEAD_EXTRACTOR_API_KEY", raising=False)
    monkeypatch.delenv("LEAD_EXTRACTOR_DATA_PATH", raising=False)
    settings = storage.load_settings()
    assert settings["api_key"] == "from-file"

    monkeypatch.setenv("LEAD_EXTRACTOR_API_KEY", "from-env")
    monkeypatch.setenv("LEAD_EXTRACTOR_DATA_PATH", str(tmp_path / "mounted-volume"))
    settings = storage.load_settings()
    assert settings["api_key"] == "from-env"
    assert settings["ollama_api_key"] == "from-env"
    assert settings["data_path"] == str(tmp_path / "mounted-volume")
