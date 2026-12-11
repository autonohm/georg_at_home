"""Download pinned dataset shards and unpack their zstd-compressed tar members.

- download: fetches a file once into a cache and checks its SHA-256
- unpack: extracts all or some `.tar.zst` members of an outer tar
"""

import hashlib
import tarfile
import urllib.request
from pathlib import Path

import zstandard

BLOCK_BYTES = 1 << 20


def download(url: str, target: Path, sha256: str) -> Path:
    """Download a file unless it is already there, then check its checksum.

    Args:
        url: Source URL (any scheme urllib understands).
        target: Local file; an existing one is not downloaded again.
        sha256: Expected SHA-256 hex digest of the file.

    Returns:
        The target path.

    Raises:
        ValueError: The file does not have the expected checksum.
    """
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading {url} ...", flush=True)
        urllib.request.urlretrieve(url, target.with_suffix(".part"))
        target.with_suffix(".part").rename(target)
    digest = hashlib.sha256()
    with target.open("rb") as stream:
        for block in iter(lambda: stream.read(BLOCK_BYTES), b""):
            digest.update(block)
    if digest.hexdigest() != sha256:
        raise ValueError(f"{target}: sha256 {digest.hexdigest()} is not the pinned {sha256}")
    return target


def unpack(shard: Path, out: Path, members: set[str] | None) -> None:
    """Extract `.tar.zst` members of an outer tar into one directory.

    Args:
        shard: Outer tar file whose members are zstd-compressed tars.
        out: Directory to extract into; created if missing.
        members: Member names to extract; None = all.
    """
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(shard) as outer:
        for member in outer:
            if members is not None and member.name not in members:
                continue
            with (
                outer.extractfile(member) as packed,
                zstandard.ZstdDecompressor().stream_reader(packed) as stream,
                tarfile.open(fileobj=stream, mode="r|") as inner,
            ):
                inner.extractall(out, filter="data")
