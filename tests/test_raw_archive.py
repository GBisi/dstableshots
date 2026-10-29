import gzip
import hashlib
import json
from pathlib import Path

import pytest

from dstableshots.raw_archive import archive_raw,verify_archive


def make_source(tmp_path):
    output=tmp_path/"outputs"/"rq2"/"test-run"
    output.mkdir(parents=True)
    (output/"manifest.json").write_text(json.dumps(dict(
        run_id="test-run",status="complete",partial=True,observations=2)))
    (output/"observations.csv.gz").write_bytes(gzip.compress(
        b"policy,shots\nG,800\nH,700\n",mtime=0))
    (output/"nested").mkdir()
    (output/"nested"/"trace.bin").write_bytes(
        b"".join(hashlib.sha256(str(i).encode()).digest() for i in range(512)))
    return output


def test_lossless_split_verify_and_restore(tmp_path):
    source=make_source(tmp_path)
    original={p.relative_to(source):p.read_bytes()
              for p in source.rglob("*") if p.is_file()}
    package=archive_raw(tmp_path,source,"rq2","test-run",chunk_bytes=1024)
    idx=verify_archive(package,destination=tmp_path/"restored")
    assert len(idx["parts"])>=2
    assert len(idx["original_files"])==3
    assert idx["archive_sha256"]
    for name,payload in original.items():
        assert (tmp_path/"restored"/name).read_bytes()==payload
    with pytest.raises(FileExistsError):
        archive_raw(tmp_path,source,"rq2","test-run",chunk_bytes=1024)


def test_corrupt_part_fails(tmp_path):
    source=make_source(tmp_path)
    package=archive_raw(tmp_path,source,"rq2","test-run",chunk_bytes=1024)
    part=next(package.glob("raw.tar.gz.part-*"))
    part.write_bytes(part.read_bytes()+b"corrupt")
    with pytest.raises(ValueError,match="corrupted"):
        verify_archive(package)


def test_incomplete_source_rejected(tmp_path):
    source=make_source(tmp_path)
    mf=source/"manifest.json"
    m=json.loads(mf.read_text())
    m["status"]="incomplete"
    mf.write_text(json.dumps(m))
    with pytest.raises(ValueError,match="incomplete"):
        archive_raw(tmp_path,source,"rq2","test-run",chunk_bytes=1024)


def test_disallow_outside_outputs(tmp_path):
    external=tmp_path/"not-outputs"
    external.mkdir()
    with pytest.raises(ValueError,match="outputs"):
        archive_raw(tmp_path,external,"rq2","x")


def test_reject_symlinked_raw(tmp_path):
    source=make_source(tmp_path)
    (source/"pointer").symlink_to(source/"manifest.json")
    with pytest.raises(ValueError,match="Symlink"):
        archive_raw(tmp_path,source,"rq2","test-run",chunk_bytes=1024)
