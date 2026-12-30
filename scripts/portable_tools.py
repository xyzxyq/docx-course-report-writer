"""Verified Windows downloads for DueDone's private virtual environment."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

# Digests published for the official release assets. Update URL and digest together.
TYPST = {
    "amd64": ("x86_64", "19ce3551153c2fe7ee9fa2f95208310c8f4d3209fedb699e0333faf8913f6736"),
    "arm64": ("aarch64", "4ab28e1b71ec3184d38d580ab797f499b6770d952b6b19167be5cea5c2662e14"),
}
TEX_URL = "https://github.com/rstudio/tinytex-releases/releases/download/v2026.12.04/TinyTeX-v2026.12.04.zip"
TEX_HASH = "9f9bcabca00fa0a776cb709c090176baf8cf1e210ec4cd23d13ead35ba24cf97"


def tex_home(venv):
    # TeX Live's Windows Perl/Lua launchers can corrupt non-ASCII prefixes.
    usual = venv / "tex"
    if usual.as_posix().isascii() or (usual / "TinyTeX").exists():
        return usual
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "DueDone"
    key = hashlib.sha256(str(venv).casefold().encode()).hexdigest()[:12]
    return base / ("tex-" + key)


def tool_dirs(venv):
    return (venv / "typst", venv / "Scripts", venv / "LibreOffice/program",
            tex_home(venv) / "TinyTeX/bin/windows")


def activate():
    """Let the absolute venv interpreter work without a PowerShell activation step."""
    if os.name == "nt" and sys.prefix != sys.base_prefix:
        folders = tool_dirs(Path(sys.prefix).resolve())
        dirs = [str(path) for path in folders if path.is_dir()]
        os.environ["PATH"] = os.pathsep.join(dict.fromkeys(dirs + os.get_exec_path()))
        font_dir = Path(sys.prefix) / "fonts" / "noto-sc"
        if font_dir.is_dir():
            existing = os.environ.get("TYPST_FONT_PATHS", "").split(os.pathsep)
            os.environ["TYPST_FONT_PATHS"] = os.pathsep.join(dict.fromkeys(filter(None, [*existing, str(font_dir)])))


def download(url, digest, folder):
    name = url.rsplit("/", 1)[-1]
    path = Path(os.environ.get("DUEDONE_CACHE") or folder) / name
    if not path.is_file():
        path = folder / name
        print(f"Downloading {name} ...", flush=True)
        with urlopen(url, timeout=60) as response, path.open("xb") as dest:
            shutil.copyfileobj(response, dest)
    sha = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(chunk)
    if sha.hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch for {name}. Check the download or DUEDONE_CACHE.")
    return path


def archive(url, digest, folder):
    return ZipFile(download(url, digest, folder))


def noto(venv):
    base = "https://raw.githubusercontent.com/notofonts/noto-cjk/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/"
    files = {
        "OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf": "2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b",
        "LICENSE": "6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2",
    }
    target = venv / "fonts/noto-sc"
    if target.exists():
        raise ValueError(f"Check fonts in {target} before retrying.")
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        folder = Path(tmp) / "noto-sc"
        folder.mkdir()
        for name, digest in files.items():
            path = download(base + name, digest, Path(tmp))
            shutil.copyfile(path, folder / path.name)
        folder.rename(target)



def typst(venv):
    arch = platform.machine().lower()
    if arch not in TYPST:
        raise ValueError(f"No bundled Typst installer for {arch}. Supply a compatible typst on PATH.")
    cpu, digest = TYPST[arch]
    url = f"https://github.com/typst/typst/releases/download/v0.15.1/typst-{cpu}-pc-windows-msvc.zip"
    target = venv / "typst"
    if target.exists():
        raise ValueError(f"Keeping existing {target}. Check fonts or use a fresh environment.")
    with tempfile.TemporaryDirectory(dir=venv) as tmp:
        with archive(url, digest, Path(tmp)) as package:
            package.extractall(tmp)
        exe, = Path(tmp).glob("*/typst.exe")
        exe.parent.rename(target)


def tinytex(venv):
    if platform.machine().lower() not in ("amd64", "arm64"):
        raise ValueError("Supply a compatible TeX distribution on PATH.")
    target = tex_home(venv) / "TinyTeX"
    if not str(target).isascii() or any(c in str(target) for c in "&|<>^%!"):
        raise ValueError("Use a short ASCII-only --venv for TinyTeX. The project itself may use Chinese.")
    print(f"Installing private TinyTeX under {target}", flush=True)
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent, ignore_cleanup_errors=True) as tmp:
            with archive(TEX_URL, TEX_HASH, Path(tmp)) as package:
                package.extractall(tmp)
            (Path(tmp) / "TinyTeX").rename(target)
    binary = target / "bin" / "windows"
    tlmgr = binary / "tlmgr.bat"
    if not tlmgr.is_file() or not tlmgr.resolve().is_relative_to(target):
        raise ValueError(f"Check the private TeX installation in {target}.")
    # Only touch the private distribution, never a system TeX tree.
    env = dict(os.environ, LANG="C", LC_ALL="C", PATH=str(binary) + os.pathsep + os.environ["PATH"])
    for args in (["update", "--self"], ["install", "ctex", "gbt7714", "fvextra", "xecjk", "zhnumber"]):
        subprocess.run([str(tlmgr), *args], cwd=target, env=env, timeout=900, check=True)


def libreoffice():
    exe = shutil.which("winget.exe")
    if not exe:
        raise ValueError("No winget. Install LibreOffice using a trusted package source, then rerun.")
    subprocess.run([exe, "install", "--id", "TheDocumentFoundation.LibreOffice", "--exact",
                    "--source", "winget", "--silent", "--disable-interactivity"],
                   check=True, timeout=900)


if __name__ == "__main__":
    for path in tool_dirs(Path(sys.prefix).resolve()):
        if path.is_dir():
            print(path)
