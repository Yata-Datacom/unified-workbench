"""Shared-file resolution order and env-based module URLs."""

from __future__ import annotations

import json

from inventory_store import schema

from workbench.config import (
    DEFAULT_MODULE_URL,
    DEMO_FILE,
    ENV_INVENTORY_DIR,
    LOCAL_FILE_ENV,
    local_file_paths,
    module_infos,
    resolve_shared_file,
)


def _doc(tmp_path):
    path = tmp_path / schema.DEFAULT_FILENAME
    path.write_text(json.dumps(schema.empty_document()), encoding="utf-8")
    return path


def test_env_dir_wins(tmp_path):
    path = _doc(tmp_path)
    src = resolve_shared_file(inventory_dir=str(tmp_path), file_arg="/nonexistent.json")
    assert src.source == "env"
    assert src.path == path


def test_file_arg_used_without_env(tmp_path):
    path = tmp_path / "custom.json"
    path.write_text(json.dumps(schema.empty_document()), encoding="utf-8")
    src = resolve_shared_file(file_arg=str(path))
    assert src.source == "file"
    assert src.path == path
    assert src.warning is None


def test_demo_fallback_when_nothing_configured():
    src = resolve_shared_file(inventory_dir="", file_arg=None)
    assert src.source == "demo"
    assert src.path == DEMO_FILE
    assert DEMO_FILE.is_file()


def test_missing_env_dir_warns_and_falls_back(tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    _doc(other)
    src = resolve_shared_file(inventory_dir=str(tmp_path), file_arg=str(DEMO_FILE))
    assert src.source == "file"
    assert src.warning is not None and ENV_INVENTORY_DIR in src.warning


def test_missing_file_arg_warns_and_falls_back_to_demo():
    src = resolve_shared_file(file_arg="/definitely/not/here.json")
    assert src.source == "demo"
    assert src.warning is not None and "not found" in src.warning


def test_module_urls_default_and_override():
    defaults = {m.key: m.url for m in module_infos(env={})}
    assert defaults == DEFAULT_MODULE_URL

    env = {"WORKBENCH_NADI_URL": "http://nadi.example:9000"}
    infos = {m.key: m.url for m in module_infos(env=env)}
    assert infos["nadi"] == "http://nadi.example:9000"
    assert infos["jalur"] == DEFAULT_MODULE_URL["jalur"]


def test_local_file_paths_unconfigured():
    paths = local_file_paths(env={})
    assert paths == {"nadi": None, "jalur": None, "perch": None}


def test_local_file_paths_from_env():
    env = {var: f"/tmp/{tool}.json" for tool, var in LOCAL_FILE_ENV.items()}
    assert local_file_paths(env=env) == {t: f"/tmp/{t}.json" for t in LOCAL_FILE_ENV}
    assert set(LOCAL_FILE_ENV) == {"nadi", "jalur", "perch"}
