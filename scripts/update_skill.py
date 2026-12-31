"""Check the official DueDone channel once per conversation. Standard library only."""
from __future__ import annotations

import argparse
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
REPO = "xyzxyq/DueDone"
STAMP = ".duedone.sha256"


def first_use(root):
    thread = os.environ.get("CODEX_THREAD_ID")
    if not thread:
        return True  # Other hosts track first use in the conversation.
    key = hashlib.sha256(f"{root}\n{thread}".encode()).hexdigest()
    marker = HOME / "cache" / "duedone" / key
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch(exist_ok=False)
    except FileExistsError:
        return False
    except OSError:
        pass
    return True


def update_git(root):
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, check=True,
                              timeout=12, encoding="utf-8", errors="replace").stdout.strip()

    origin = git("remote", "get-url", "origin").removesuffix("/").removesuffix(".git")
    if origin not in {f"https://github.com/{REPO}", f"git@github.com:{REPO}", f"ssh://git@github.com/{REPO}"}:
        return {"status": "kept", "reason": "非官方 Git 来源"}
    git("fetch", "--quiet", "--no-tags", "--no-recurse-submodules", "origin", "refs/heads/main")
    target = git("rev-parse", "FETCH_HEAD")
    if git("rev-parse", "HEAD") == target:
        return {"status": "current", "version": target}
    if git("branch", "--show-current") != "main" or git("status", "--porcelain"):
        return {"status": "kept", "reason": "非 main 分支或存在本地改动"}
    if git("merge-base", "HEAD", target) != git("rev-parse", "HEAD"):
        return {"status": "kept", "reason": "本地有独立提交"}
    git("merge", "--ff-only", "--no-overwrite-ignore", target)
    return {"status": "updated", "version": target}


def fingerprint(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if path.is_symlink():
            raise ValueError("安装目录有符号链接")
        if path.is_dir() or path == root / STAMP or path.name == ".DS_Store" or path.name.startswith("._"):
            continue
        if path.parent.name == "__pycache__" and path.suffix == ".pyc":
            continue
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def unpack(bundle, folder):
    if sum(item.file_size for item in bundle.infolist()) > 256 * 1024**2:
        raise ValueError("安装包超出大小限制")
    for name in bundle.namelist():
        if (not name.startswith("duedone/") or "\\" in name or ":" in name
                or any(p in ("", ".", "..") or p.endswith((" ", ".")) for p in name.rstrip("/").split("/"))):
            raise ValueError("安装包路径不合法")
    bundle.extractall(folder)
    root = folder / "duedone"
    for file in ("SKILL.md", "scripts/update_skill.py", "scripts/live_review.py", "scripts/bootstrap.py"):
        if not (root / file).is_file():
            raise ValueError("安装包不完整")
    return root


def stamp(archive):
    # The release digest authenticates the download. This inventory detects later local edits.
    with tempfile.TemporaryDirectory() as tmp, ZipFile(archive, "a") as bundle:
        if "duedone/" + STAMP in bundle.namelist():
            raise ValueError("安装包已记录文件指纹")
        bundle.writestr("duedone/" + STAMP, fingerprint(unpack(bundle, Path(tmp))))


def version(tag):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("未识别的正式版本号")
    return tuple(map(int, tag[1:].split(".")))


def latest():
    url = f"https://api.github.com/repos/{REPO}/releases/latest"
    with urlopen(Request(url, headers={"User-Agent": "DueDone"}), timeout=6) as response:
        return json.load(response)


def update_zip(root):
    info = latest()
    tag = info["tag_name"]
    local = max((p.stem for p in (root / "docs/releases").glob("v*.md")), key=version)
    if version(tag) <= version(local):
        return {"status": "current", "version": local}
    if not (root / STAMP).is_file():
        return {"status": "kept", "reason": "缺少安装时的文件指纹，保留本地副本"}
    baseline = (root / STAMP).read_text(encoding="ascii")
    if fingerprint(root) != baseline:
        return {"status": "kept", "reason": "存在本地改动"}
    name = f"DueDone-{tag}.zip"
    digest = next((a.get("digest") for a in info["assets"] if a["name"] == name), None)
    if not digest or not re.fullmatch("sha256:[a-f0-9]{64}", digest):
        raise ValueError("正式版缺少 SHA-256 校验值")
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        folder = Path(tmp)
        archive = folder / name
        url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
        with urlopen(url, timeout=30) as response, archive.open("xb") as dest:
            shutil.copyfileobj(response, dest)
        if "sha256:" + hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
            raise ValueError("下载校验失败")
        with ZipFile(archive) as bundle:
            incoming = unpack(bundle, folder)
        if not (incoming / f"docs/releases/{tag}.md").is_file() or fingerprint(incoming) != (incoming / STAMP).read_text():
            raise ValueError("版本或文件指纹不符")
        if fingerprint(root) != baseline:
            return {"status": "kept", "reason": "下载期间本地文件已变化"}
        backups = HOME / "backups" / "duedone"
        backups.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix=local + "-", dir=backups)) / "previous"
        # Keep a complete rollback copy outside skill discovery. A cross-volume move fails safely.
        root.rename(backup)
        try:
            incoming.rename(root)
        except BaseException:
            backup.rename(root)
            raise
    return {"status": "updated", "version": tag, "backup": str(backup)}


def check(root, force=False):
    if not force and not first_use(root):
        return {"status": "already_checked"}
    try:
        return update_git(root) if (root / ".git").exists() else update_zip(root)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, HTTPException, subprocess.SubprocessError) as exc:
        return {"status": "kept", "reason": str(exc)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="在本次对话中重新检查")
    parser.add_argument("--stamp", type=Path, help="发布时为全新的 ZIP 写入文件指纹")
    args = parser.parse_args()
    if args.stamp:
        stamp(args.stamp)
    else:
        print(json.dumps(check(ROOT, args.force), ensure_ascii=False))
