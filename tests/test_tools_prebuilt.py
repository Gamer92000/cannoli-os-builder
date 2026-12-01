from __future__ import annotations

import hashlib
import json
import stat
import zipfile
from pathlib import Path

import pytest

from cannoli_os import prepare, system, tools_prebuilt
from cannoli_os.tools_prebuilt import LICENSES, MAGISK, SOURCE, built

POLICY = b"\x7fELF-magiskpolicy\x00"


@pytest.fixture
def policy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(system, "POLICY_SHA", hashlib.sha256(POLICY).hexdigest())
    monkeypatch.setattr(tools_prebuilt, "POLICY_SHA", system.POLICY_SHA)
    path = tmp_path / "magiskpolicy32"
    path.write_bytes(POLICY)
    return path


def test_the_source_pin_is_the_preparer_s() -> None:
    _, version, _, url, digest, _ = SOURCE
    assert (url, digest) == (prepare.MAGISK_URL, prepare.MAGISK_SHA)
    assert version == prepare.MAGISK_URL.rsplit("/", 2)[-2]


def test_the_source_has_its_licence_text_in_the_repository() -> None:
    assert (LICENSES / SOURCE[5]).is_file()
    assert "Version 3, 29 June 2007" in (LICENSES / "GPL-3.0.txt").read_text()


def test_archive_is_deterministic_and_names_itself_by_what_it_holds(
    policy: Path, tmp_path: Path
) -> None:
    manifest = built(policy=policy, output=tmp_path / "first")
    name = "cannoli-tools-" + tools_prebuilt.identity(manifest["files"]) + ".zip"
    built(policy=policy, output=tmp_path / "second")
    archive = tmp_path / "first" / name
    assert archive.read_bytes() == (tmp_path / "second" / name).read_bytes()
    with zipfile.ZipFile(archive) as zipped:
        infos = zipped.infolist()
        assert [info.filename for info in infos] == [
            "NOTICE.txt",
            "magiskpolicy",
            "tools.json",
        ]
        assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in infos)
        assert [stat.S_IMODE(info.external_attr >> 16) == 0o755 for info in infos] == [
            False,
            True,
            False,
        ]
        assert json.loads(zipped.read("tools.json")) == manifest
        assert zipped.read("magiskpolicy") == POLICY
    assert manifest["magisk"] == MAGISK
    assert manifest["product"] == "cannoli"
    assert set(manifest["files"]) == {"magiskpolicy"}
    assert (tmp_path / "first/SHA256SUMS").read_text() == (
        hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + name + "\n"
    )


def test_notice_names_the_tool_s_licence_and_where_its_source_is(
    policy: Path, tmp_path: Path
) -> None:
    built(policy=policy, output=tmp_path / "out")
    notice = tools_prebuilt.notice()
    _, version, licence, url, digest, text = SOURCE
    assert version in notice and licence in notice and url in notice
    assert digest in notice
    assert "lib/armeabi-v7a/libmagiskpolicy.so, unmodified" in notice
    assert notice.endswith("\n")
    assert (LICENSES / text).read_text().rstrip() in notice


def test_pack_rejects_a_policy_tool_that_is_not_magisk_s(
    policy: Path, tmp_path: Path
) -> None:
    policy.write_bytes(b"another magiskpolicy")
    with pytest.raises(ValueError, match="Unexpected policy executable"):
        built(policy=policy, output=tmp_path / "out")


def test_pack_needs_a_new_output_directory(policy: Path, tmp_path: Path) -> None:
    (tmp_path / "out").mkdir()
    with pytest.raises(FileExistsError):
        built(policy=policy, output=tmp_path / "out")
