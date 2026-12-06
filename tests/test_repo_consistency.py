"""Repository hygiene: templates, requirements, ignore rules, docs and the frontend client must agree with the code.
These are static file checks (no services, models or network)."""

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest

from pkb.api.app import build_router
from pkb.config import _SPEC, ENV_NAMES

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "data", "logs", "dist", ".pytest_cache", ".ruff_cache"}


def _files():
    for p in ROOT.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            yield p


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _req_names(text: str) -> set[str]:
    out = set()
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if line and not line.startswith("-"):
            out.add(re.split(r"[<>=!~\[ ]", line, maxsplit=1)[0].lower().replace("_", "-"))
    return out


# ---- configuration template ---------------------------------------------------------------------------------------------------
def test_env_template_matches_the_settings_table():
    entries = {}
    for line in _read("env.example").splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            entries[k.strip()] = v.strip()
    assert set(entries) == set(ENV_NAMES)
    for _attr, env_name, _parse, default in _SPEC:
        assert entries[env_name] == default.strip(), f"{env_name}: template says {entries[env_name]!r}, code default is {default!r}"


def test_toml_template_only_uses_real_settings_keys():
    from pkb.config import settings_field_names

    keys = {m.group(1) for m in re.finditer(r"^#\s*([a-z_]+)\s*=", _read("config.toml.example"), re.M)}
    assert keys and keys <= set(settings_field_names())


def test_no_environment_file_is_shipped():
    names = {p.name for p in _files()}
    assert ".env" not in names and "config.toml" not in names


# ---- requirements ----------------------------------------------------------------------------------------------------------------
def test_requirements_match_pyproject():
    deps = tomllib.loads(_read("pyproject.toml"))["project"]["dependencies"]
    assert _req_names("\n".join(deps)) == _req_names(_read("requirements.txt"))


def test_ci_requirements_are_a_subset_and_exclude_heavy_libraries():
    ci, full = _req_names(_read("requirements-ci.txt")), _req_names(_read("requirements.txt"))
    assert ci <= full
    assert not ci & {"chromadb", "sentence-transformers", "mlflow", "torch"}


def test_imports_are_declared_dependencies():
    declared = _req_names(_read("requirements.txt")) | {"pkb"}
    alias = {"yaml": "pyyaml", "docx": "python-docx", "dotenv": "python-dotenv", "sentence_transformers": "sentence-transformers",
             "multipart": "python-multipart", "torch": "sentence-transformers"}  # torch is imported lazily and arrives with sentence-transformers
    stdlib = set(sys.stdlib_module_names)
    found = set()
    for p in (ROOT / "src").rglob("*.py"):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
            for n in names:
                top = n.split(".")[0]
                if top and top not in stdlib and top != "pkb":
                    found.add(alias.get(top, top).replace("_", "-").lower())
    assert found <= declared, f"imported but not in requirements.txt: {sorted(found - declared)}"


# ---- ignore rules and shipped files ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("pattern", [".env", "data/", "node_modules", "dist", ".venv", "__pycache__", "*.safetensors", "*.gguf", "*.db"])
def test_gitignore_covers(pattern):
    assert pattern in _read(".gitignore").splitlines() or any(pattern in ln for ln in _read(".gitignore").splitlines())


def test_nothing_that_must_not_ship_is_in_the_tree():
    banned = {".db", ".sqlite3", ".gguf", ".safetensors", ".pt", ".onnx", ".zip", ".npy"}
    for p in _files():
        if "__pycache__" in p.parts:
            continue
        assert p.suffix.lower() not in banned, f"unexpected binary/data file: {p.relative_to(ROOT)}"
        assert p.stat().st_size < 3_000_000, f"unexpectedly large file: {p.relative_to(ROOT)}"


REQUIRED = [
    "README.md", "pyproject.toml", "requirements.txt", "requirements-dev.txt", "requirements-ci.txt", "env.example", "config.toml.example",
    ".gitignore", ".github/workflows/ci.yml", "scripts/setup_windows.ps1", "scripts/run_app.bat", "scripts/build_frontend.ps1",
    "scripts/dev_frontend.ps1", "scripts/run_tests.ps1", "scripts/create_shortcut.ps1", "eval/benchmark.yaml", "frontend/package.json",
    "docs/windows setup.md", "docs/usage guide.md", "docs/configuration.md", "docs/architecture.md", "docs/api.md", "docs/evaluation.md",
    "docs/evidence checks.md", "docs/troubleshooting.md", "docs/target pc checklist.md", "docs/limitations.md", "docs/reuse report.md",
    "docs/design system.md",
]


@pytest.mark.parametrize("rel", REQUIRED)
def test_required_file_exists(rel):
    assert (ROOT / rel).is_file(), rel


# ---- documentation coverage ----------------------------------------------------------------------------------------------------------
def test_every_setting_is_documented():
    doc = _read("docs/configuration.md")
    missing = [n for n in ENV_NAMES if n not in doc]
    assert not missing, missing


def test_every_cli_command_is_documented():
    from pkb.cli import build_parser

    sub = next(a for a in build_parser()._actions if a.dest == "cmd")
    readme = _read("README.md") + _read("docs/usage guide.md") + _read("docs/evaluation.md")
    missing = [c for c in sub.choices if f"pkb {c}" not in readme]
    assert not missing, missing


def _api_routes(make_services):
    routes = {(m, r.path) for r in build_router(make_services()).routes for m in r.methods - {"HEAD", "OPTIONS"}}
    assert len(routes) >= 20, "route discovery found too few routes"
    return routes


def test_every_api_route_is_documented(make_services):
    doc = _read("docs/api.md")
    missing = [f"{m} {p}" for m, p in sorted(_api_routes(make_services)) if f"{m} {p}" not in doc]
    assert not missing, missing


def test_frontend_client_only_calls_existing_routes(make_services):
    def norm(p: str) -> str:
        return re.sub(r"\{[^}]*\}", "{}", p)

    routes = {norm(p) for _, p in _api_routes(make_services)}
    client = _read("frontend/src/api/client.ts")
    used = set()
    for m in re.finditer(r"""['`](/api/[^'`?]*)""", client):
        used.add(norm(re.sub(r"\$\{[^}]*\}", "{}", m.group(1))))
    assert used, "no API paths found in the client"
    assert used <= routes, f"client calls routes the backend does not have: {sorted(used - routes)}"


def test_ci_workflow_runs_the_lightweight_checks():
    ci = _read(".github/workflows/ci.yml")
    for cmd in ("ruff check", "pytest", "npm run typecheck", "npm test", "npm run build"):
        assert cmd in ci
    assert "requirements-dev.txt" in ci and "requirements.txt" not in ci.replace("requirements-dev.txt", "")
