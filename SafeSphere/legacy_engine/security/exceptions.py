"""Custom exception hierarchy with classification for fault isolation."""

from __future__ import annotations


class SafeSphereError(Exception):
    """Base error."""

    kind = "GENERAL"
    stage = "GENERAL"

    def human(self) -> str:
        return str(self)


class ValidationError(SafeSphereError):
    kind = "VALIDATION"
    stage = "VALIDATING"


class UnsupportedFormatError(ValidationError):
    def human(self) -> str:
        return f"Unsupported file format: {self}"


class FileTooLargeError(ValidationError):
    def human(self) -> str:
        return f"File too large: {self}"


class CorruptFileError(ValidationError):
    kind = "CORRUPT"
    stage = "PARSING"

    def human(self) -> str:
        return f"File could not be parsed (corrupt or unreadable): {self}"


class ZipSafetyError(ValidationError):
    kind = "ZIP_SAFETY"
    stage = "VALIDATING"

    def human(self) -> str:
        return f"Archive rejected for safety: {self}"


class InsufficientTextError(ValidationError):
    kind = "INSUFFICIENT_TEXT"
    stage = "PARSING"

    def human(self) -> str:
        return f"Insufficient extractable text: {self}"


class OCRFailureError(ValidationError):
    kind = "OCR_FAILURE"
    stage = "PARSING"

    def human(self) -> str:
        return f"OCR failed to recover text: {self}"


class ExtractionError(SafeSphereError):
    kind = "EXTRACTION"
    stage = "EXTRACTING"


class ModelTimeoutError(ExtractionError):
    kind = "MODEL_TIMEOUT"


class BatchCriticalError(SafeSphereError):
    """Failure of a shared dependency — the only thing allowed to stop a batch."""

    kind = "BATCH_CRITICAL"


class JDFailureError(BatchCriticalError):
    kind = "JD_PROCESSING"
    stage = "JD_PROCESSING"


class ModelLoadError(BatchCriticalError):
    kind = "MODEL_LOAD"


class InvalidInputError(SafeSphereError):
    kind = "INVALID_INPUT"