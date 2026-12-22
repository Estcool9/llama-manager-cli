import json
from pathlib import Path
from llm_manager_cli import cli

def test_default_config_is_created(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "APP_DIR", tmp_path)
    monkeypatch.setattr(cli, "CONFIG", tmp_path / "config.json")
    data = cli.load_config()
    assert data["default_endpoint"] == "local"
    assert data["endpoints"]["local"]["base_url"].endswith("/v1")

def test_config_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "APP_DIR", tmp_path)
    monkeypatch.setattr(cli, "CONFIG", tmp_path / "config.json")
    cli.save_config({"default_endpoint":"x","endpoints":{"x":{"base_url":"http://localhost:8080/v1"}},"models":[]})
    assert json.loads((tmp_path/"config.json").read_text())["default_endpoint"] == "x"
