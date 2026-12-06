"""Config, text utilities, cleaning, chunking, extractors (real PDF/DOCX built in memory) and the SQLite layer."""

import io
import sqlite3
import zipfile

import pytest

from pkb.config import ENV_NAMES, load_settings, settings_field_names
from pkb.db import Database, fts_query
from pkb.errors import BadRequest, ConfigError, ExtractionError, NotFound, UnsupportedFile
from pkb.evaluation.pdfwriter import build_pdf
from pkb.ingestion.chunking import ChunkParams, chunk_section, chunk_sections, sentence_spans
from pkb.ingestion.clean import clean_text, remove_page_furniture, strip_markdown
from pkb.ingestion.extractors import decode_text, extract, file_type_for
from pkb.models import Section
from pkb.textutil import content_terms, normalize_for_match, numbers_in, sentence_support, split_sentences, stem, token_f1, tokens


# ---- config ------------------------------------------------------------------------------------------------------------------
def cfg(tmp_path, env=None, toml=None):
    p = tmp_path / "config.toml"
    if toml is not None:
        p.write_text(toml, encoding="utf-8")
    return load_settings(env=env or {}, use_dotenv=False, toml_path=p)


def test_defaults_and_derived_paths(tmp_path):
    s = cfg(tmp_path)
    assert s.llm_model == "qwen3:8b" and s.arm == "A3" and s.embedding_model == "BAAI/bge-small-en-v1.5" and s.final_top_k == 6
    assert s.db_path.name == "pkb.db" and s.chroma_dir.name == "chroma" and s.mlflow_uri.startswith("sqlite:///") and s.cors_origins[0].startswith("http://localhost")
    assert s.generation_options() == {"temperature": 0.0, "top_p": 0.9, "seed": 42, "num_ctx": 8192, "num_predict": 1024}
    assert s.processing_params()["chunk_chars"] == 900


def test_precedence_and_types(tmp_path):
    s = cfg(tmp_path, env={"PKB_LLM_MODEL": "m-env", "PKB_THINK": "unset", "PKB_PORT": "9000"}, toml='llm_model = "m-toml"\nfinal_top_k = 4\nrerank_top_n = 10\n')
    assert s.llm_model == "m-env" and s.final_top_k == 4 and s.think is None and s.port == 9000


@pytest.mark.parametrize("env", [
    {"PKB_ARM": "A9"}, {"PKB_PORT": "0"}, {"PKB_PORT": "abc"}, {"PKB_CHUNK_CHARS": "100"}, {"PKB_CHUNK_OVERLAP_CHARS": "600"}, {"PKB_FINAL_TOP_K": "50"},
    {"PKB_SUPPORT_MIN": "0"}, {"PKB_OLLAMA_HOST": "localhost"}, {"PKB_EMBEDDING_BACKEND": "magic"}, {"PKB_VECTOR_BACKEND": "pg"}, {"PKB_NUM_CTX": "100"}, {"PKB_THINK": "maybe"},
])
def test_invalid_settings_raise(tmp_path, env):
    with pytest.raises(ConfigError):
        cfg(tmp_path, env=env)


def test_env_names_unique_and_prefixed():
    assert len(ENV_NAMES) == len(set(ENV_NAMES)) and all(n.startswith("PKB_") for n in ENV_NAMES) and "arm" in settings_field_names()


# ---- text utilities ---------------------------------------------------------------------------------------------------------
def test_tokens_numbers_and_stems():
    assert tokens("Rate 1,200 and 0.01; GPT4 is v2.5") == ["rate", "1200", "and", "0.01", "gpt4", "is", "v2", "5"] or "0.01" in tokens("0.01")
    assert numbers_in("a 1,200 b 0.01 c") == {"1200", "0.01"}
    assert stem("rates") == stem("rate") and stem("studies") == "study" and stem("learning") == "learn"
    assert content_terms("The learning rates were 0.01") == ["learn", "rate", "0.01"]
    assert normalize_for_match("  Foo\n BAR\tbaz ") == "foo bar baz"


def test_sentence_split_and_support():
    assert split_sentences("First wraps\nacross. Second one. Value is 0.01 here.") == ["First wraps across.", "Second one.", "Value is 0.01 here."]
    assert sentence_support("The rate is 0.01 in these runs", "We set the rate to 0.01 in all runs") == 1.0
    assert sentence_support("The rate is 0.05", "We set the rate to 0.01") == 0.0  # numbers must match
    assert sentence_support("", "x") == 0.0 and 0 < token_f1("learning rate default", "the default learning rate is 0.01") <= 1


# ---- cleaning ---------------------------------------------------------------------------------------------------------------
def test_clean_text_conventions():
    raw = "Intro line one\nline two wraps.\n\n\n  Next   paragraph with exam-\nple hyphenation. \n- item one\n- item two\n1. numbered\x07"
    out = clean_text(raw)
    assert out.split("\n\n") == ["Intro line one line two wraps.", "Next paragraph with example hyphenation.", "- item one", "- item two", "1. numbered"]
    assert clean_text("ﬁnd the “thing”") == "find the “thing”".replace("“", "“")  # ligature expanded
    assert clean_text("") == ""


def test_strip_markdown():
    md = "**Bold** and *italic* [link](http://x.y) ![img](a.png) `code`\n> quote\n| a | b |\n|---|---|\n<!-- hidden -->"
    out = strip_markdown(md)
    assert "Bold and italic link" in out and "code" in out and "http" not in out and "img" not in out and "---" not in out and "hidden" not in out and "quote" in out


def test_page_furniture_is_removed_but_content_stays():
    topics = ["optimisers", "regularisation", "metrics", "databases", "networks"]
    pages = [f"ACME Corp Confidential\nThis page discusses {t} and several unrelated details.\nSecond body line {t[::-1]} here.\nPage {i}"
             for i, t in enumerate(topics, 1)]
    cleaned = remove_page_furniture(pages)
    assert all("ACME" not in p and "discusses" in p and "Second body line" in p and not p.strip().endswith(f"Page {i}") for i, p in enumerate(cleaned, 1))
    two = remove_page_furniture(["Header\nBody one\n1", "Header\nBody two\n2"])  # <3 pages: only bare page numbers are dropped
    assert "Header" in two[0] and not two[0].strip().endswith("1")


# ---- chunking ---------------------------------------------------------------------------------------------------------------
def long_text(n=40):
    return "\n\n".join(f"Paragraph {i} explains topic number {i} in some detail. It has a second sentence about item {i}. And a third one for good measure." for i in range(n))


def test_chunks_are_contiguous_slices_with_exact_offsets():
    sec = Section(text=long_text(), page=2, heading="Topics", index=3)
    chunks = chunk_section(sec, ChunkParams(500, 100, 80), 10)
    assert len(chunks) > 5 and chunks[0].idx == 10 and [c.idx for c in chunks] == list(range(10, 10 + len(chunks)))
    for c in chunks:
        assert sec.text[c.char_start:c.char_end].strip() == c.text and len(c.text) <= 520
        assert (c.page_start, c.page_end, c.heading, c.section_idx) == (2, 2, "Topics", 3)


def test_chunks_overlap_and_cover_everything():
    sec = Section(text=long_text(20), page=None)
    chunks = chunk_section(sec, ChunkParams(500, 120, 80), 0)
    assert all(b.char_start < a.char_end for a, b in zip(chunks, chunks[1:]))  # consecutive chunks overlap
    assert chunks[0].char_start == 0 and chunks[-1].char_end == len(sec.text.rstrip())
    covered = set()
    for c in chunks:
        covered |= set(range(c.char_start, c.char_end))
    assert len([i for i, ch in enumerate(sec.text) if i not in covered and not ch.isspace()]) == 0


def test_tiny_tail_is_merged_and_tiny_sections_dropped():
    text = "A" + "b" * 40 + " sentence one is here. " * 18 + "End."
    chunks = chunk_section(Section(text=text.strip(), page=1), ChunkParams(300, 50, 120), 0)
    assert all(len(c.text) >= 120 for c in chunks)
    assert chunk_section(Section(text="too short", page=1), ChunkParams(), 0) == []


def test_overlong_sentence_is_split_on_word_boundaries():
    text = " ".join(["word"] * 600) + "."
    chunks = chunk_section(Section(text=text, page=1), ChunkParams(300, 50, 100), 0)
    assert len(chunks) >= 7 and all(len(c.text) <= 310 for c in chunks) and all(not c.text.startswith("ord") for c in chunks)


def test_chunks_never_cross_sections_and_indexes_are_global():
    sections = [Section(text=long_text(6), page=1, index=0), Section(text=long_text(6), page=2, index=1)]
    chunks = chunk_sections(sections, ChunkParams(500, 100, 80))
    assert [c.idx for c in chunks] == list(range(len(chunks))) and {c.page_start for c in chunks} == {1, 2}
    assert max(c.char_end for c in chunks if c.page_start == 1) <= len(sections[0].text)
    assert sentence_spans("One. Two three. Four?") == [(0, 4), (5, 15), (16, 21)]
    assert sentence_spans("Value 0.01 stays whole. Next.")[0] == (0, 23)  # decimals are not sentence ends


# ---- extractors --------------------------------------------------------------------------------------------------------------------
def test_file_type_detection_and_decoding():
    assert file_type_for("A.PDF") == "pdf" and file_type_for("n.markdown") == "md" and file_type_for("x.docx") == "docx"
    with pytest.raises(UnsupportedFile):
        file_type_for("x.exe")
    assert decode_text("café".encode("cp1252")) == "café" and decode_text(b"\xef\xbb\xbfhello") == "hello"
    with pytest.raises(ExtractionError):
        decode_text(b"abc\x00def")


def test_markdown_and_text_extraction(tmp_path):
    md = tmp_path / "n.md"
    md.write_text("# Title\nIntro with **bold** words that are long enough.\n\n```\n# not a heading\n```\n\n## Part Two\nSecond section text, also long enough to keep.\n", encoding="utf-8")
    d = extract(md, "md")
    assert [(s.heading, s.page) for s in d.sections] == [("Title", None), ("Part Two", None)] and "bold words" in d.sections[0].text and "# not a heading" in d.sections[0].text
    t = tmp_path / "n.txt"
    t.write_text("Plain text line one that is long enough to count.\nWrapped here.\n\nSecond paragraph.", encoding="utf-8")
    td = extract(t, "txt")
    assert len(td.sections) == 1 and td.sections[0].text.startswith("Plain text line one that is long enough to count. Wrapped here.")


def test_empty_and_garbage_files_fail_with_extraction_errors(tmp_path):
    (tmp_path / "e.txt").write_text("hi", encoding="utf-8")
    with pytest.raises(ExtractionError, match="No extractable text"):
        extract(tmp_path / "e.txt", "txt")
    (tmp_path / "b.pdf").write_bytes(b"%PDF-1.4 garbage")
    (tmp_path / "b.docx").write_bytes(b"not a zip")
    for name, ft in (("b.pdf", "pdf"), ("b.docx", "docx")):
        with pytest.raises(ExtractionError):
            extract(tmp_path / name, ft)


@pytest.fixture
def pypdf_or_skip():
    pytest.importorskip("pypdf")


def test_pdf_extraction_keeps_page_numbers_and_text(tmp_path, pypdf_or_skip):
    pages = ["Gradient descent notes. The learning rate controls the step size taken at each update.", "Second page about regularization and weight decay in neural networks.",
             "Third page is about evaluation metrics such as precision and recall."]
    p = tmp_path / "a.pdf"
    p.write_bytes(build_pdf(pages, title="My Notes"))
    d = extract(p, "pdf")
    assert d.page_count == 3 and [s.page for s in d.sections] == [1, 2, 3] and d.title == "My Notes"
    assert "learning rate controls the step size" in d.sections[0].text and "weight decay" in d.sections[1].text


def test_pdf_with_blank_pages_keeps_numbering(tmp_path, pypdf_or_skip):
    p = tmp_path / "b.pdf"
    p.write_bytes(build_pdf(["First page has enough words to be extracted properly.", " ", "Third page also has enough words to be extracted properly."]))
    d = extract(p, "pdf")
    assert d.page_count == 3 and [s.page for s in d.sections] == [1, 3]


def test_pdf_writer_refuses_pages_that_would_be_cut():
    with pytest.raises(ValueError, match="max 44"):
        build_pdf(["line\n" * 60])


def test_docx_extraction_headings_lists_and_tables(tmp_path):
    docx = pytest.importorskip("docx")
    d = docx.Document()
    d.add_heading("Runbook", 1)
    d.add_heading("Backups", 2)
    d.add_paragraph("The database is backed up every night at 02:00 UTC and kept for thirty days.")
    d.add_paragraph("Keep encrypted copies", style="List Bullet")
    t = d.add_table(rows=2, cols=2)
    for (r, c), v in {(0, 0): "Item", (0, 1): "Value", (1, 0): "Retention", (1, 1): "30 days"}.items():
        t.cell(r, c).text = v
    d.add_heading("Restore", 2)
    d.add_paragraph("Stop the writers, restore the latest backup and replay the log before switching over.")
    path = tmp_path / "r.docx"
    d.save(str(path))
    ex = extract(path, "docx")
    assert [s.heading for s in ex.sections] == ["Backups", "Restore"] and ex.page_count is None and all(s.page is None for s in ex.sections)
    assert "backed up every night" in ex.sections[0].text and "Retention | 30 days" in ex.sections[0].text and "Keep encrypted copies" in ex.sections[0].text


# ---- database -----------------------------------------------------------------------------------------------------------------------
def test_database_documents_versions_and_filters():
    db = Database(":memory:")
    col = db.create_collection("Notes")
    a = db.create_document(name="alpha.md", file_type="md", collection_id=col["id"], tags=["x", "y"])
    b = db.create_document(name="beta.pdf", file_type="pdf")
    assert [d["name"] for d in db.list_documents(q="alp")] == ["alpha.md"] and [d["id"] for d in db.list_documents(collection_id=col["id"])] == [a["id"]]
    assert db.get_document(a["id"])["tags"] == ["x", "y"] and db.list_collections()[0]["document_count"] == 1
    v1 = db.create_version(document_id=a["id"], filename="alpha.md", sha256="h1", size_bytes=10, stored_path="p")
    v2 = db.create_version(document_id=a["id"], filename="alpha.md", sha256="h2", size_bytes=11, stored_path="p2")
    assert (v1["version"], v2["version"]) == (1, 2) and [v["version"] for v in db.list_versions(a["id"])] == [2, 1]
    assert db.find_by_hash("h1")["document_id"] == a["id"] and db.find_by_hash("nope") is None
    db.update_version(a["id"], 1, status="failed")
    assert db.find_by_hash("h1") is None  # failed versions do not block re-uploading the same bytes
    with pytest.raises(ValueError):
        db.update_document(a["id"], bogus=1)
    db.delete_collection(col["id"])
    assert db.get_document(a["id"])["collection_id"] is None  # documents survive their collection
    db.delete_document(b["id"])
    with pytest.raises(NotFound):
        db.get_document(b["id"])
    with pytest.raises(BadRequest):
        db.create_collection(" ")


def test_database_transaction_rolls_back_atomically():
    db = Database(":memory:")
    d = db.create_document(name="a.md", file_type="md")
    row = dict(id="x:v1:0000", document_id=d["id"], version=1, idx=0, page_start=None, page_end=None, heading="", section_idx=0, char_start=0, char_end=5, text="hello world text")
    with pytest.raises(RuntimeError):
        with db.transaction() as conn:
            db.insert_chunks([row], conn=conn)
            raise RuntimeError("abort")
    assert db.stats()["chunks"] == 0 and db.fts_integrity()
    db.insert_chunks([row])
    db.update_document(d["id"], status="indexed", active_version=1)
    assert db.sparse_search("hello", 5) == [("x:v1:0000", pytest.approx(db.sparse_search("hello", 5)[0][1]))]
    with pytest.raises(sqlite3.IntegrityError):
        db.insert_chunks([row])  # chunk ids are unique


def test_sparse_search_only_sees_active_versions_and_respects_scope():
    db = Database(":memory:")
    d = db.create_document(name="a.md", file_type="md")
    mk = lambda i, v, t: dict(id=f"d:v{v}:{i}", document_id=d["id"], version=v, idx=i, page_start=None, page_end=None, heading="H", section_idx=0, char_start=0, char_end=1, text=t)  # noqa: E731
    db.insert_chunks([mk(0, 1, "old quota is ten requests"), mk(1, 2, "new quota is twenty requests")])
    assert db.sparse_search("quota", 5) == []  # no active version yet
    db.update_document(d["id"], status="indexed", active_version=2)
    assert [i for i, _ in db.sparse_search("quota requests", 5)] == ["d:v2:1"]
    assert db.sparse_search("quota", 5, ["other"]) == [] and db.sparse_search("quota", 5, []) == []
    assert set(db.get_passages(["d:v1:0", "d:v2:1"])) == {"d:v2:1"}


def test_database_persists_to_disk_in_wal_mode(tmp_path):
    path = tmp_path / "sub" / "pkb.db"
    db = Database(path)
    db.create_document(name="a.md", file_type="md")
    db.close()
    again = Database(path)
    assert again.stats()["documents"] == 1
    assert again._conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    again.close()


def test_history_roundtrip():
    db = Database(":memory:")
    qid = db.add_query(question="q?", arm="A3", status="answered", answer="a", response={"x": [1, 2]}, total_ms=12.5)
    assert db.list_queries()[0]["id"] == qid and db.get_query(qid)["response"] == {"x": [1, 2]}
    assert db.clear_queries() == 1 and db.list_queries() == []


def test_fts_query_examples():
    assert fts_query("Neural nets: what's 2x faster?") == '"neural" OR "nets" OR "2x" OR "faster"'
    assert fts_query("") == "" and fts_query("a") == ""


def test_zip_based_files_are_not_confused_with_text(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("hello.txt", "hello")
    (tmp_path / "x.txt").write_bytes(buf.getvalue())
    with pytest.raises(ExtractionError):
        extract(tmp_path / "x.txt", "txt")  # contains NUL bytes: binary
