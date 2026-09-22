"""ZIP safety — traversal, bombs, count, nesting."""

import io
import zipfile

import pytest

from app.security.exceptions import ZipSafetyError
from app.security.file_security import ZipSafety


@pytest.fixture
def zip_safety():
    return ZipSafety()


def _make_zip(members: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in members:
            zf.writestr(name, data)
    return buf.getvalue()


def test_happy_path_extracts_allowed_members(tmp_path, zip_safety):
    data = _make_zip([("a.txt", b"hello world resume text"), ("b.txt", b"another resume")])
    members = zip_safety.extract_safe(data, str(tmp_path))
    assert len(members) == 2
    assert {m["filename"] for m in members} == {"a.txt", "b.txt"}


def test_path_traversal_rejected(tmp_path, zip_safety):
    data = _make_zip([("../evil.txt", b"nope")])
    with pytest.raises(ZipSafetyError):
        zip_safety.extract_safe(data, str(tmp_path))


def test_disallowed_member_type_rejected(tmp_path, zip_safety):
    data = _make_zip([("evil.exe", b"MZ")])
    with pytest.raises(ZipSafetyError):
        zip_safety.extract_safe(data, str(tmp_path))


def test_nested_archive_rejected(tmp_path, zip_safety):
    data = _make_zip([("inner.zip", b"PK\x03\x04 bogus content")])
    with pytest.raises(ZipSafetyError):
        zip_safety.extract_safe(data, str(tmp_path))


def test_compression_bomb_rejected(tmp_path):
    import zlib

    ratio_zip = ZipSafety()
    # force a very small compression ratio limit for the test
    ratio_zip.max_ratio = 2.0
    payload = b"A" * 100_000
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bomb.txt", payload)
    with pytest.raises(ZipSafetyError):
        ratio_zip.extract_safe(buf.getvalue(), str(tmp_path))


def test_bad_zip_rejected(tmp_path, zip_safety):
    with pytest.raises(ZipSafetyError):
        zip_safety.extract_safe(b"not a zip at all", str(tmp_path))