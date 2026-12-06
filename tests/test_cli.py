"""Command line entry points, with the model-free backends and a temporary data folder (no Ollama, no models, no network)."""

import json

import pytest

from conftest import LEARNING
from pkb import cli

ISOLATED = {"PKB_EMBEDDING_BACKEND": "hashing", "PKB_VECTOR_BACKEND": "memory", "PKB_RERANKER_BACKEND": "none"}


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    # load_settings(use_dotenv=True) would read a developer's .env; point the project root's data somewhere harmless instead
    for k, v in {**ISOLATED, "PKB_DATA_DIR": str(tmp_path / "data"), "PKB_LOG_DIR": str(tmp_path / "logs")}.items():
        monkeypatch.setenv(k, v)
    return tmp_path


def test_parser_covers_all_documented_commands():
    parser = cli.build_parser()
    for argv in (["serve"], ["ingest", "a.txt"], ["query", "why?"], ["check-index"], ["doctor"], ["eval", "validate"], ["eval", "run", "--arms", "A0,A3"]):
        assert parser.parse_args(argv).func


def test_parser_rejects_unknown_arm_and_action():
    parser = cli.build_parser()
    for argv in (["query", "q", "--arm", "A9"], ["eval", "explode"], []):
        with pytest.raises(SystemExit):
            parser.parse_args(argv)


def test_ingest_then_duplicate_is_refused(isolated, capsys):
    note = isolated / "learning.txt"
    note.write_text(LEARNING, encoding="utf-8")
    assert cli.main(["ingest", str(note)]) == 0
    assert "indexed" in capsys.readouterr().out
    # a second ingest of identical bytes is refused as a duplicate, with a readable message and a non-zero exit
    assert cli.main(["ingest", str(note)]) == 1
    assert "already" in capsys.readouterr().out.lower()


def test_ingest_missing_file_is_reported_not_a_traceback(isolated, capsys):
    assert cli.main(["ingest", str(isolated / "nope.txt")]) == 1
    assert "cannot read" in capsys.readouterr().out


def test_check_index_on_an_empty_library(isolated, capsys):
    assert cli.main(["check-index"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is True


def test_invalid_configuration_is_reported_with_exit_code_2(isolated, monkeypatch, capsys):
    monkeypatch.setenv("PKB_ARM", "A7")
    assert cli.main(["check-index"]) == 2
    assert "PKB_ARM" in capsys.readouterr().err
