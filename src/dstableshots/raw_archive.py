"""Lossless compressed and chunked raw-data archives, published directly to main.

This is a *repository artifact transport*, not an experiment or a statistics
pipeline. Each original byte is SHA-256 indexed and restorable.
"""
from __future__ import annotations

import fcntl
import gzip
import hashlib
import json
import re
import shutil
import tarfile
import tempfile
from pathlib import Path

DEFAULT_CHUNK_BYTES = 32 * 1024 * 1024
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def sha256_file(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            digest.update(block)
    return digest.hexdigest()


def _safe_name(value):
    if not SAFE_NAME.fullmatch(value):
        raise ValueError("RQ and run IDs must be safe single path components")
    return value


def archive_raw(root, source, rq, run_id, *, chunk_bytes=DEFAULT_CHUNK_BYTES):
    """Build a verifiable lossless tar.gz split into <= chunk_bytes Git blobs.

    Caller is responsible for publishing. Source directory must be under
    ignored outputs/, must have a completed manifest, and is never modified.
    """
    root=Path(root).resolve()
    source=Path(source).resolve()
    rq=_safe_name(rq)
    run_id=_safe_name(run_id)
    output_root=(root/"outputs").resolve()
    try:
        relative=source.relative_to(output_root)
    except ValueError as exc:
        raise ValueError("Raw source must be under repository outputs/") from exc
    if not relative.parts or not source.is_dir():
        raise ValueError("Source must be a specific run output directory")
    if not (1024 <= chunk_bytes <= 64*1024*1024):
        raise ValueError("Chunk size must be between 1 KiB and 64 MiB")
    mf=source/"manifest.json"
    if not mf.is_file() or mf.is_symlink():
        raise ValueError("A run manifest is required for safe publication")
    metadata=json.loads(mf.read_text())
    if metadata.get("status") not in (None,"complete"):
        raise ValueError("Cannot publish an incomplete experiment")
    if metadata.get("status") is None and not isinstance(metadata.get("observations"),int):
        raise ValueError("Legacy run must have a final observations count")
    if metadata.get("run_id") not in (None,run_id):
        raise ValueError("Run ID mismatches the source manifest")

    directory=root/"results"/"raw_archive"/rq/run_id
    if directory.exists():
        raise FileExistsError("Archive already exists; never overwrite: "+str(directory))
    files=sorted((p for p in source.rglob("*") if p.is_file()),
                 key=lambda p:p.relative_to(source).as_posix())
    if not files:
        raise ValueError("Nothing to archive")
    entries=[]
    for path in files:
        if path.is_symlink():
            raise ValueError("Symlink files are prohibited: "+str(path))
        rel=path.relative_to(source).as_posix()
        if not rel or any(part in (".","..") for part in Path(rel).parts):
            raise ValueError("Unsafe relative path")
        entries.append(dict(path=rel,bytes=path.stat().st_size,
                            sha256=sha256_file(path)))
    # Never mix this temporary archive with the source we are archiving.
    with tempfile.TemporaryDirectory(prefix="dstableshots-archive-",
                                     dir=output_root) as scratch:
        compressed=Path(scratch)/"raw.tar.gz"
        with compressed.open("wb") as stream:
            with gzip.GzipFile(fileobj=stream,mode="wb",filename="",mtime=0,
                               compresslevel=6) as zipped:
                with tarfile.open(fileobj=zipped,mode="w") as tar:
                    for record,path in zip(entries,files):
                        st=path.stat()
                        header=tarfile.TarInfo(record["path"])
                        header.size=st.st_size
                        header.mode=0o644
                        header.uid=0;header.gid=0
                        header.uname="";header.gname=""
                        header.mtime=0
                        with path.open("rb") as data:
                            tar.addfile(header,data)
        full_sha=sha256_file(compressed)
        directory.mkdir(parents=True)
        parts=[]
        with compressed.open("rb") as f:
            index=0
            while True:
                chunk=f.read(chunk_bytes)
                if not chunk:break
                filename=f"raw.tar.gz.part-{index:05d}"
                target=directory/filename
                target.write_bytes(chunk)
                parts.append(dict(name=filename,bytes=len(chunk),
                                  sha256=hashlib.sha256(chunk).hexdigest()))
                index+=1
        package=dict(format="dstableshots-raw-targz-v1",
                     rq=rq,run_id=run_id,source_path="outputs/"+relative.as_posix(),
                     note="Lossless bytes; concat all parts in order, then tar -xzf",
                     original_files=entries,archive_sha256=full_sha,
                     archive_bytes=compressed.stat().st_size,
                     parts=parts,source_manifest=metadata)
        (directory/"archive_index.json").write_text(json.dumps(package,indent=2)+"\n")
    verify_archive(directory)
    return directory


def verify_archive(directory, *, destination=None):
    """Verify every chunk and archive; optionally restore and verify each file."""
    directory=Path(directory).resolve()
    index=json.loads((directory/"archive_index.json").read_text())
    if index.get("format")!="dstableshots-raw-targz-v1":
        raise ValueError("Unsupported archive format")
    files=index["original_files"]
    segments=index["parts"]
    if not files or not segments:
        raise ValueError("Archive has no files or segments")
    digest=hashlib.sha256()
    total=0
    with tempfile.TemporaryDirectory(prefix="dstableshots-verify-",
                                     dir=directory.parent) as tmp:
        archive=Path(tmp)/"raw.tar.gz"
        with archive.open("wb") as out:
            for part in segments:
                if Path(part["name"]).name!=part["name"]:
                    raise ValueError("Unsafe part name")
                source=directory/part["name"]
                if source.stat().st_size!=part["bytes"] or sha256_file(source)!=part["sha256"]:
                    raise ValueError("Archive part corrupted: "+part["name"])
                with source.open("rb") as f:
                    for block in iter(lambda:f.read(1024*1024),b""):
                        digest.update(block)
                        out.write(block)
                        total+=len(block)
        if total!=index["archive_bytes"] or digest.hexdigest()!=index["archive_sha256"]:
            raise ValueError("Combined archive checksum mismatch")
        with tarfile.open(archive,"r:gz") as tar:
            actual=tar.getmembers()
            if len(actual)!=len(files):
                raise ValueError("Archive file count mismatch")
            for member,record in zip(actual,files):
                name=record["path"]
                if (not member.isfile() or member.name!=name or
                        Path(name).is_absolute() or
                        any(x in ("..",".") for x in Path(name).parts)):
                    raise ValueError("Unsafe or mismatched archived member")
                if member.size!=record["bytes"]:
                    raise ValueError("Archived member length mismatch")
                stream=tar.extractfile(member)
                if stream is None:raise ValueError("Archived member not readable")
                md=hashlib.sha256()
                restored=None
                if destination is not None:
                    destroot=Path(destination).resolve()
                    restored=destroot/name
                    restored.parent.mkdir(parents=True,exist_ok=True)
                    out=restored.open("wb")
                else:
                    out=None
                try:
                    for block in iter(lambda:stream.read(1024*1024),b""):
                        md.update(block)
                        if out is not None:out.write(block)
                finally:
                    if out is not None:out.close()
                    stream.close()
                if md.hexdigest()!=record["sha256"]:
                    raise ValueError("Archived member checksum mismatch: "+name)
    return index


def archive_and_publish(root,source,rq,run_id,*,chunk_bytes=DEFAULT_CHUNK_BYTES):
    """Publish only after successful complete-run archival and verification.

    A push failure leaves intact local source, result archive, and local git
    commit. Never force-push. Run on main with a clean tracked worktree.
    """
    from .git_publish import git,publish_results
    root=Path(root).resolve()
    # Serialize Git write operations from independent DGX shard jobs.
    lock_name=git(root,"rev-parse","--git-path","dstableshots-raw-publish.lock").stdout.strip()
    lock_path=Path(lock_name)
    if not lock_path.is_absolute():
        lock_path=root/lock_path
    with lock_path.open("a+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        branch=git(root,"symbolic-ref","--quiet","--short","HEAD").stdout.strip()
        if branch!="main":
            raise RuntimeError("Auto-publishing raw data requires checked-out main")
        if git(root,"status","--porcelain","--untracked-files=no").stdout.strip():
            raise RuntimeError("Tracked modifications/staged changes; refusing publish")
        directory=archive_raw(root,source,rq,run_id,chunk_bytes=chunk_bytes)
        sha=publish_results(root,directory,
                            commit_message=f"raw({rq}): archive complete {run_id}")
        return directory,sha
