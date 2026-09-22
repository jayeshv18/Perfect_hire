from __future__ import annotations


class ResumeJobPlatformError(Exception):
    """Base domain exception for platform logic."""


class InvalidFileError(ResumeJobPlatformError):
    pass


class UnsupportedFileTypeError(InvalidFileError):
    pass


class DocumentProcessingError(ResumeJobPlatformError):
    pass


class CandidateProcessingError(ResumeJobPlatformError):
    pass


class JobProcessingError(ResumeJobPlatformError):
    pass


class BatchProcessingError(ResumeJobPlatformError):
    pass


class LocalModelUnavailableError(ResumeJobPlatformError):
    pass


class PersistenceError(ResumeJobPlatformError):
    pass
