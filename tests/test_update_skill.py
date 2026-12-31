"""Local fixtures exercise both installers without contacting GitHub."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts import update_skill as update


class Updates(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.use = stack.enter_context
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = self.home / "skills" / "duedone"
        self.use(patch.object(update, "HOME", self.home))
        self.use(patch.dict(os.environ, CODEX_THREAD_ID="first"))

    def bundle(self, tag):
        archive = self.home / f"DueDone-{tag}.zip"
        with ZipFile(archive, "w") as z:
            for item in ("SKILL.md", "scripts/bootstrap.py", "scripts/live_review.py",
                         "scripts/update_skill.py", f"docs/releases/{tag}.md"):
                z.writestr("duedone/" + item, tag)
        update.stamp(archive)
        return archive

    def releases(self):
        with ZipFile(self.bundle("v1.9.0")) as archive:
            archive.extractall(self.root.parent)
        incoming = self.bundle("v1.10.0")
        data = incoming.read_bytes()
        release = dict(tag_name="v1.10.0", assets=[dict(name=incoming.name, digest="sha256:" + sha256(data).hexdigest())])
        self.use(patch.object(update, "latest", return_value=release))
        return self.use(patch.object(update, "urlopen", side_effect=lambda *a, **kw: BytesIO(data)))

    def test_once_per_chat_even_when_offline(self):
        with patch.object(update, "latest", side_effect=TimeoutError) as lookup:
            self.assertEqual(update.check(self.root)["status"], "kept")
            self.assertEqual(update.check(self.root)["status"], "already_checked")
            os.environ["CODEX_THREAD_ID"] = "second"
            update.check(self.root)
            self.assertEqual(lookup.call_count, 2)

    def test_release_backup_and_no_repeat_download(self):
        download = self.releases()
        result = update.check(self.root)
        self.assertEqual(result["status"], "updated", result)
        self.assertEqual((Path(result["backup"]) / "SKILL.md").read_text(), "v1.9.0")
        self.assertEqual((self.root / "SKILL.md").read_text(), "v1.10.0")
        self.assertEqual(update.check(self.root, force=True)["status"], "current")
        self.assertEqual(download.call_count, 1)

    def test_local_edit_and_invalid_download(self):
        download = self.releases()
        note = self.root / "notes.md"
        note.write_text("personal")
        self.assertEqual(update.check(self.root)["status"], "kept")
        download.assert_not_called()
        self.assertEqual(note.read_text(), "personal")
        note.unlink()
        download.side_effect = lambda *a, **kw: BytesIO(b"corrupt")
        self.assertEqual(update.check(self.root, force=True)["status"], "kept")
        self.assertEqual((self.root / "SKILL.md").read_text(), "v1.9.0")

    def test_rollback_on_install_failure(self):
        self.releases()
        rename = Path.rename
        def fail_install(src, dest):
            if src.name == "duedone" and dest == self.root:
                raise PermissionError("locked")
            return rename(src, dest)
        with patch.object(Path, "rename", fail_install):
            self.assertEqual(update.check(self.root)["status"], "kept")
        self.assertEqual((self.root / "SKILL.md").read_text(), "v1.9.0")

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_fast_forward_clean_clone_only(self):
        origin = self.home / "origin"
        def git(cwd, *args):
            subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True)
        git(self.home, "init", "-b", "main", str(origin))
        def commit(version):
            (origin / "SKILL.md").write_text(version)
            git(origin, "add", "SKILL.md")
            git(origin, "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-m", version)
        commit("v1")
        git(self.home, "clone", str(origin), str(self.root))
        commit("v2")
        self.assertEqual(update.check(self.root)["status"], "kept")
        run = subprocess.run
        def local_mirror(cmd, **kwargs):
            if cmd[1:3] == ["remote", "get-url"]:
                return subprocess.CompletedProcess(cmd, 0, "https://github.com/xyzxyq/DueDone.git")
            return run(cmd, **kwargs)
        with patch.object(subprocess, "run", local_mirror):
            note = self.root / "scratch"
            note.write_text("private")
            self.assertEqual(update.check(self.root, force=True)["status"], "kept")
            note.unlink()
            result = update.check(self.root, force=True)
            self.assertEqual(result["status"], "updated", result)
            self.assertEqual((self.root / "SKILL.md").read_text(), "v2")
