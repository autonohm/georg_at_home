import hashlib
import io
import tarfile

import pytest
import zstandard

from sim_worlds import shards


def _tar_zst(name: str, text: bytes) -> bytes:
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as inner:
        info = tarfile.TarInfo(name)
        info.size = len(text)
        inner.addfile(info, io.BytesIO(text))
    return zstandard.ZstdCompressor().compress(raw.getvalue())


def _add(outer: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    outer.addfile(info, io.BytesIO(data))


def test_download_checks_the_sha256(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"shard")
    good = hashlib.sha256(b"shard").hexdigest()
    target = shards.download(source.as_uri(), tmp_path / "cache" / "shard.tar", good)
    assert target.read_bytes() == b"shard"
    with pytest.raises(ValueError):
        shards.download(source.as_uri(), target, "0" * 64)


def test_unpack_extracts_only_the_chosen_members(tmp_path):
    shard = tmp_path / "shard.tar"
    with tarfile.open(shard, "w") as outer:
        _add(outer, "a.tar.zst", _tar_zst("a.txt", b"A"))
        _add(outer, "b.tar.zst", _tar_zst("b.txt", b"B"))
    shards.unpack(shard, tmp_path / "out", {"a.tar.zst"})
    assert (tmp_path / "out" / "a.txt").read_text() == "A"
    assert not (tmp_path / "out" / "b.txt").exists()
