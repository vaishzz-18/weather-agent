from weather_agent import config


def test_cloud_secrets_and_environment_precedence(monkeypatch):
    monkeypatch.setattr(config, "load_dotenv", lambda: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    settings = config.Settings.load({"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"})
    assert settings.api_key == "test-key"
    assert settings.model == "test-model"
    assert "test-key" not in repr(settings)
    monkeypatch.setenv("GEMINI_MODEL", "environment-model")
    assert config.Settings.load({"GEMINI_API_KEY": "test-key"}).model == "environment-model"
