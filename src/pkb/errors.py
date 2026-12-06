"""Typed errors. `code` is stable and shown to the user; `hint` says what to do next; `status` is the HTTP status."""


class PkbError(Exception):
    code = "error"
    hint = ""
    status = 500

    def __init__(self, message: str, hint: str | None = None):
        super().__init__(message)
        if hint is not None:
            self.hint = hint


class ConfigError(PkbError):
    code = "config"
    status = 500


class NotFound(PkbError):
    code = "not_found"
    status = 404


class BadRequest(PkbError):
    code = "bad_request"
    status = 400


class DuplicateDocument(PkbError):
    code = "duplicate_document"
    status = 409
    hint = "This exact file is already in the library."

    def __init__(self, message: str, existing_id: str):
        super().__init__(message)
        self.existing_id = existing_id


class UnsupportedFile(PkbError):
    code = "unsupported_file"
    status = 415
    hint = "Supported types: PDF, DOCX, TXT and Markdown."


class FileTooLarge(PkbError):
    code = "file_too_large"
    status = 413


class ExtractionError(PkbError):
    code = "extraction_failed"
    status = 422
    hint = "The file could not be read. Scanned PDFs without a text layer are not supported (no OCR)."


class Busy(PkbError):
    code = "busy"
    status = 409
    hint = "Another operation on this document is still running. Try again in a moment."


class EmbeddingError(PkbError):
    code = "embedding_failed"
    hint = "Check the embedding model name in the settings and that it is downloaded."


class VectorStoreError(PkbError):
    code = "vector_store"


class LLMError(PkbError):
    code = "llm"
    status = 502


class LLMUnavailable(LLMError):
    code = "llm_unavailable"
    hint = "Start Ollama (tray app or `ollama serve`) and check PKB_OLLAMA_HOST."


class LLMModelMissing(LLMError):
    code = "llm_model_missing"
    hint = "Install the model on this PC: ollama pull <model>  (see PKB_LLM_MODEL)."


class LLMBadResponse(LLMError):
    code = "llm_bad_response"
