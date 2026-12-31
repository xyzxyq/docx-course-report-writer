"""Exercise the actual loopback server, agent CLI and immutable PDF versions."""
import http.client
import json
import os
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import urlsplit
from zipfile import ZipFile

import pymupdf
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/live_review.py"


class ReviewHTTP(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.session = self.root / "session"
        self.output = self.root / "final"

    def make_source(self, text, count):
        target = self.root / f"{text}.docx"
        doc = Document()
        for i in range(count):
            if i:
                doc.add_page_break()
            doc.add_paragraph(text + str(i))
        doc.save(target)
        return target

    def cmd(self, command, *args):
        return [sys.executable, "-B", str(CLI), command, "--session", str(self.session), *map(str, args)]

    def call(self, command, *args, fail=False):
        # A new LibreOffice profile can take longer than a control request.
        timeout = 120 if command in {"start", "first", "publish"} else 15
        r = subprocess.run(self.cmd(command, *args), capture_output=True, encoding="utf-8", timeout=timeout)
        self.assertEqual(bool(r.returncode), fail, r.stderr + r.stdout)
        return json.loads(r.stderr if fail else r.stdout)

    def attach(self, result):
        url = urlsplit(result["url"])
        self.assertEqual(url.hostname, "127.0.0.1")
        self.port, self.token = url.port, url.fragment
        self.assertFalse(result["browser_requested"])

    def api(self, url, data=None, expected=200, **headers):
        client = http.client.HTTPConnection("127.0.0.1", self.port, timeout=6)
        try:
            headers = {"Authorization": "Bearer " + self.token, "Content-Type": "application/json",
                       "Origin": f"http://127.0.0.1:{self.port}", **headers}
            client.request("POST" if data is not None else "GET", "/api/" + url,
                           data if isinstance(data, bytes) else json.dumps(data) if data is not None else None, headers)
            response = client.getresponse()
            raw = response.read()
            self.assertEqual(response.status, expected, raw[:240])
            return json.loads(raw) if raw and "json" in response.getheader("Content-Type") else raw
        finally:
            client.close()

class InteractiveReview(ReviewHTTP):
    def test_interactive_wait_survives_handoffs(self):
        with subprocess.Popen(self.cmd("setup", "--output", self.output, "--no-open", "--wait", "--timeout", 8),
                              stdout=subprocess.PIPE, encoding="utf-8") as proc:
            self.attach(json.loads(proc.stdout.readline()))
            self.addCleanup(self.call, "stop")
            form = dict(title="课程报告", template="builtin", style="课程心得", format="typst",
                        logo="none", ai=False, identity="placeholder")
            self.api("intake", dict(revision=0, form=form))
            self.assertEqual(json.loads(proc.communicate(timeout=10)[0])["event"], "intake.submitted")
        with subprocess.Popen(self.cmd("return", "--message", "请核对课程名", "--timeout", 8),
                              stdout=subprocess.PIPE, encoding="utf-8") as proc:
            self.assertEqual(json.loads(proc.stdout.readline())["event"], "batch.returned")
            state = self.api("state")
            self.assertEqual(state["protocol"], 2)
            self.assertNotIn("interactive", state)
            self.api("intake", dict(revision=state["revision"], form=dict(form, course="新课程📝")))
            self.assertEqual(json.loads(proc.communicate(timeout=10)[0])["answers"]["course"], "新课程📝")
        returned = self.call("return", "--message", "请核对署名", "--no-wait", "--timeout", 1)
        self.assertEqual(returned["event"], "batch.returned")


class WriteSetup(ReviewHTTP):
    def setUp(self):
        super().setUp()
        self.project = self.root / "project"
        self.project.mkdir()
        self.form = dict(title="课程报告", template="builtin", style="课程心得", format="typst",
                         logo="none", ai=False, identity="placeholder")
        self.attach(self.call("setup", "--no-open", "--project-root", self.project, "--output", self.output))
        self.addCleanup(self.call, "stop")

    def test_layout_sketch_and_guidance_before_first(self):
        spec = dict(requirements="一级标题三号黑体，正文五号宋体，1.5 倍行距", layout="正文小四楷体，首行缩进两字符")
        rules = self.api("layout", spec)
        self.assertEqual(rules, dict(body=dict(font="楷体", size=12), h1=dict(font="黑体", size=16), line=1.5, indent=2))
        self.assertEqual(self.api("layout", {"requirements": "对比一号线和二号线，正文不要宋体，用仿宋。"}),
                         {"body": {"font": "仿宋"}})
        self.assertEqual(self.api("layout", {"layout": "封面标题二号黑体。正文12pt，行距固定值20磅。"}),
                         {"body": {"size": 12}, "line": 20})
        self.api("layout", {"layout": []}, expected=400)
        self.api("intake", dict(revision=0, form=dict(self.form, **spec)))
        self.assertEqual(self.call("wait")["answers"]["typesetting"], rules)
        source = self.project / "草稿.md"
        image = self.project / "插图.png"
        shutil.copyfile(ROOT / "assets/logo.png", image)
        source.write_text("# 开头\n一段正文\n![示意图](插图.png)", encoding="utf-8")
        self.call("progress", "--step", "3/9", "--message", "写作中", "--source", source)
        for step in ("0/1", "3/2", "3/0", "x", "25%"):
            self.call("progress", "--step", step, "--message", "无效", fail=True)
        self.call("progress", "--message", "继续写作")
        self.assertEqual(self.api("state")["step"], "3/9")

        def changed(phase, old=None):
            end = time.monotonic() + 10
            while time.monotonic() < end:
                state = self.api("state")
                self.assertEqual(state["version"], 0)
                self.assertNotIn(str(self.root), json.dumps(state))
                live = state["live"]
                if live["phase"] == phase and live.get("id") != old:
                    return f'live/{live["id"]}/'
                time.sleep(.12)
            self.fail(str(live))

        url = changed("ready")
        blocks = self.api(url + "pages")["blocks"]
        self.assertEqual(blocks[1], ["p", "一段正文"])
        self.assertNotIn("插图.png", str(blocks))
        self.assertTrue(self.api(url + "page-1.png").startswith(b"\x89PNG"))
        self.api(url + "page-1.png", expected=401, Authorization="")
        self.api(url + "page-2.png", expected=404)
        source.write_text("![越界](../插图.png)", encoding="utf-8")
        self.assertEqual(changed("error"), url)
        self.assertEqual(self.api(url + "pages")["blocks"], blocks)
        source.write_text("新段落\n![新图](待补.png)", encoding="utf-8")
        current = changed("ready", int(url.split("/")[1]))
        self.assertNotIn("image", self.api(current + "pages")["blocks"][-1][1])
        self.api(url + "pages", expected=404)
        self.assertFalse(list(self.session.rglob("*.pdf")))
        msg = dict(revision=1, after=0, message="先解释边界")
        self.api("guidance", msg)
        self.api("guidance", msg, expected=409)
        self.api("guidance", dict(msg, after=1, message="   "), expected=400)
        reply = self.call("progress", "--message", "核对意见")
        self.assertEqual(reply["guidance"], ["先解释边界"])
        self.assertEqual(reply["through"], 1)
        result = self.call("first", "--source", source, fail=True)
        self.assertIn("--ack", result["error"])
        self.call("progress", "--message", "完成", "--ack", 2, fail=True)
        self.call("progress", "--message", "完成", "--ack", 1)
        self.call("return", "--message", "请核对要求")
        self.api(current + "pages", expected=404)
        self.assertNotIn("live", self.api("state"))

    def test_feedback_during_export_prevents_stale_first_version(self):
        from unittest.mock import patch
        from argparse import Namespace
        with patch.object(sys, "path", [str(CLI.parent), *sys.path]):
            import live_review

        self.api("intake", dict(revision=0, form=self.form))
        self.call("wait")
        staged = self.session / "temporary-version"

        def during_export(root, args):
            staged.mkdir()
            self.api("guidance", dict(revision=1, after=0, message="请调整章节顺序"))
            return {"dir": staged.name}

        with patch.object(live_review, "prepare", during_export), self.assertRaisesRegex(ValueError, "--ack"):
            live_review.first_draft(self.session, Namespace())
        self.assertFalse(staged.exists())
        self.assertEqual(self.api("state")["version"], 0)
        self.assertEqual(self.call("wait", "--recover")["guidance"], ["请调整章节顺序"])

    def test_image_is_a_template_and_never_an_editable_draft(self):
        from urllib.parse import urlencode
        upload = "upload?" + urlencode(dict(role="template", revision=0, name="报告模板.PNG"))
        data = (ROOT / "assets/logo.png").read_bytes()
        self.api(upload, data, **{"Content-Type": "application/octet-stream"})
        self.api("intake", dict(revision=1, form=dict(self.form, template="existing")), expected=400)
        self.api("intake", dict(revision=1, form=dict(self.form, template="provided")))
        event = self.call("wait", "--timeout", "2")
        template, = event["answers"]["materials"]
        self.assertEqual(template["role"], "template")
        self.assertEqual(Path(template["path"]).read_bytes(), data)

    def test_material_boundaries_and_private_handoff(self):
        from urllib.parse import urlencode
        source = self.project / "演示资料.csv"
        source.write_text("test,1")
        outside = self.root / "other.csv"
        outside.write_text("outside")
        escape = "escape.csv"
        try:
            (self.project / escape).symlink_to(outside)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            # Non-admin Windows accounts can create a directory junction.
            import _winapi
            external = self.root / "external"
            external.mkdir()
            (external / "other.csv").write_text("outside")
            _winapi.CreateJunction(str(external), str(self.project / "junction"))
            escape = "junction/other.csv"
        (self.project / ".private.txt").write_text("private")
        for path in ("../other.csv", str(outside), escape, ".private.txt", "missing.pdf"):
            self.api("link", dict(role="reference", path=path, revision=0), expected=400)
        link = dict(role="reference", path=source.name, revision=0)
        state = self.api("link", link)
        self.api("link", link, expected=409)
        self.api("remove", dict(id=state["materials"][0]["id"], revision=1))
        self.assertEqual(source.read_text(), "test,1")
        binary = {"Content-Type": "application/octet-stream"}
        for name in ("../source.png", "bad.exe", "bad.svg/../x.png", "x.html", ".env"):
            self.api("upload?" + urlencode(dict(role="logo", revision=2, name=name)), b"x", 400, **binary)
        upload = "upload?" + urlencode(dict(role="logo", revision=2, name="学校.png"))
        self.api(upload, b"xyz", expected=401, Authorization="", **binary)
        data = (ROOT / "assets/logo.png").read_bytes()
        state = self.api(upload, data, **binary)
        self.assertNotIn(str(self.root), json.dumps(state))
        self.assertEqual(state["materials"][0]["size"], len(data))
        self.api("intake", dict(revision=3, form=dict(self.form, logo="provided")))
        self.api("remove", dict(revision=4, id=state["materials"][0]["id"]), expected=409)
        event = self.call("wait", "--timeout", "2")
        self.assertEqual(event["event"], "intake.submitted")
        self.assertEqual(Path(event["answers"]["materials"][0]["path"]).read_bytes(), data)
        self.assertNotIn(str(self.root), json.dumps(self.api("state")))
        self.assertEqual(self.call("wait", "--recover"), event)
        self.call("wait", fail=True)
        self.call("return", "--message", "请确认学校")
        state = self.api("state")
        self.assertEqual(state["status"], "setup")
        self.assertEqual(state["form"]["logo"], "provided")
        self.assertEqual(len(state["materials"]), 1)

    def test_validation_before_writing_and_draft_recovery(self):
        self.call("first", "--source", self.make_source("test", 1), fail=True)
        for extra in (dict(student_id="00"), dict(logo="official"), dict(ai=True, count=0, vector=False),
                      dict(ai=False, vector=True), dict(template="provided"), dict(logo="provided"),
                      dict(unknown=True), dict(diagram="script"), dict(style=""), dict(ai=1)):
            self.api("intake", dict(revision=0, form={**self.form, **extra}), expected=400)
        valid = dict(self.form, identity="fill", student_id="001", ai=True, count=2, vector=True,
                     vector_format="svg", logo="official", school="示例大学", diagram="tikz")
        self.api("intake", dict(revision=0, form=valid))
        self.api("intake", dict(revision=0, form=valid), expected=409)
        self.call("stop")
        self.attach(self.call("resume", "--no-open"))
        event = self.call("wait")
        self.assertEqual(event["answers"], dict(valid, task="create", materials=[]))
        self.call("first", "--source", self.make_source("incompatible", 1), fail=True)
        self.assertEqual(self.api("state")["status"], "drafting")


@unittest.skipUnless(shutil.which("soffice") or shutil.which("libreoffice"), "LibreOffice not installed")
class LiveReview(ReviewHTTP):
    def setUp(self):
        super().setUp()
        self.source = self.make_source("version-one", 2)
        self.attach(self.call("start", "--no-open", "--output", self.output, "--source", self.source))
        self.addCleanup(self.call, "stop")

    def prepare(self, image=False):
        note = {"id": "n1", "kind": "image" if image else "comment", "page": 1,
                "key": "1.1", "body": "Add a figure" if image else "Rewrite",
                "ver": 1, "rects": [[.05, .07, .5, .05]]}
        if image:
            note.update(place="段后", vector=False, count=1, requiresApproval=True)
        return {"revision": 0, "base": 1, "draft": {"notes": [note], "quick": None, "edit": None}}

    def queue(self, image=False):
        draft = self.prepare(image)
        self.assertEqual(self.api("draft", draft)["revision"], 1)
        self.api("draft", draft, expected=409)
        submit = {"id": "batch1", "base": 1, "revision": 1}
        a = self.api("submit", submit)
        self.assertEqual(a, self.api("submit", submit))
        self.api("submit", {**submit, "id": "another"}, expected=409)
        return submit

    def test_live_copy_follows_saves_without_publishing(self):
        self.queue()
        self.call("wait", "--timeout", 2)
        args = ("--batch", "batch1", "--message", "排版中")
        self.call("progress", *args, "--source", self.source, fail=True)
        work = self.make_source("copy", 2)
        self.call("progress", *args, "--source", work)

        def wait_for(phase, old=None):
            until = time.monotonic() + 25
            while time.monotonic() < until:
                state = self.api("state")
                self.assertNotIn(str(self.root), json.dumps(state))
                self.assertEqual((state["status"], state["version"], state["batches"]), ("working", 1, []))
                live = state["live"]
                if live["phase"] == phase and (not old or old != live.get("id")):
                    return live
                time.sleep(.1)
            self.fail(f"Live PDF never reached {phase}: {live}")

        first = wait_for("ready")
        url = f'live/{first["id"]}/'
        self.assertEqual(self.api(url + "pages")["pages"][0]["lines"][0][1], "copy0")
        image = self.api(url + "page-1.png")
        self.assertTrue(image.startswith(b"\x89PNG"))
        self.api(url + "pages", expected=401, Authorization="")
        self.api(url + "diff", expected=404)
        self.api("draft", self.prepare(), expected=409)
        work.write_bytes(b"incomplete save")
        self.assertEqual(wait_for("error")["id"], first["id"])
        self.assertEqual(self.api(url + "page-1.png"), image)
        for text in ("intermediate", "corrected"):
            self.make_source(text, 3).replace(work)
        second = wait_for("ready", first["id"])
        self.api(url + "pages", expected=404)
        final_url = f'live/{second["id"]}/pages'
        self.assertEqual(self.api(final_url)["pages"][2]["lines"][0][1], "corrected2")
        self.call("return", *args)
        self.assertNotIn("live", self.api("state"))
        self.api(final_url, expected=404)
        self.assertEqual(self.api("v/1/pages")["pages"][0]["lines"][0][1], "version-one0")
        self.assertEqual(len(list(self.session.glob("version-*"))), 1)

    def test_real_wait_publish_restart_and_finish(self):
        version = self.api("v/1/pages")
        self.assertEqual(len(version["pages"]), 2)
        self.assertEqual(version["pages"][1]["lines"][0][1], "version-one1")
        self.assertTrue(self.api("v/1/page-1.png").startswith(b"\x89PNG"))
        self.assertEqual(self.call("wait", "--timeout", 1)["event"], "waiting")
        with subprocess.Popen(self.cmd("wait", "--watch", "--timeout", 8),
                              stdout=subprocess.PIPE, encoding="utf-8") as proc:
            submit = self.queue()
            batch = json.loads(proc.communicate(timeout=10)[0].splitlines()[-1])
        self.assertEqual(batch["event"], "batch.submitted")
        self.assertEqual(batch["notes"][0]["context"]["block"], "version-one0")
        self.call("wait", fail=True)
        self.assertEqual(self.call("wait", "--recover")["batch"], "batch1")
        self.call("progress", "--batch", "batch1", "--message", "In progress", "--step", "1/2")
        self.assertEqual(self.api("state")["step"], "1/2")
        self.assertEqual(self.api("state")["message"], "In progress")
        revised = self.make_source("version-two", 3)
        args = ("--batch", "batch1", "--source", revised, "--summary", "Updated")
        original = self.source.read_bytes()
        self.source.write_text("External change")
        self.call("publish", *args, fail=True)
        self.source.write_bytes(original)
        self.assertEqual(self.call("publish", *args)["version"], 2)
        self.assertNotIn("step", self.api("state"))
        self.call("publish", *args, fail=True)
        self.assertEqual(self.api("submit", submit)["version"], 2)
        self.api("draft", self.prepare(), expected=409)
        self.assertEqual(len(self.api("v/2/pages")["pages"]), 3)
        self.assertTrue(any("version-two" in d["text"] for d in self.api("v/2/diff")))
        self.assertEqual(Path(batch["editable_snapshot"]).read_bytes(), original)
        self.call("stop")
        self.assertEqual(self.call("wait")["event"], "review.paused")
        self.attach(self.call("resume", "--no-open"))
        self.assertEqual(self.api("state")["version"], 2)
        self.api("finish", {"base": 1, "revision": 2}, expected=409)
        self.api("finish", {"base": 2, "revision": 1}, expected=409)
        self.assertFalse(self.output.exists())
        request = {"base": 2, "revision": 2}
        result = self.api("finish", request)
        self.assertEqual(result["status"], "finished")
        self.assertEqual(result["format"], "docx")
        self.assertNotIn(str(self.root), json.dumps(result))
        self.assertEqual(len(list(self.output.iterdir())), 2)
        self.assertEqual(self.api("finish", request), result)
        self.api("finish", {"base": 1, "revision": 2}, expected=409)
        actual = self.call("wait")
        self.assertEqual(actual["event"], "review.finished")
        delivery = actual["delivery"]
        self.assertEqual(Path(delivery["editable"]).read_bytes(), revised.read_bytes())
        self.assertEqual(hashlib.sha256(Path(delivery["pdf"]).read_bytes()).hexdigest(), delivery["pdf_sha"])
        self.assertEqual(len(list(self.output.iterdir())), 2)
        self.assertEqual(self.call("deliver"), delivery)

    def test_page_boundaries_and_illustration_routes(self):
        draft = self.prepare(True)
        note = draft["draft"]["notes"][0]
        for method in ("unknown", "tikz", "mermaid", "ai_vector"):
            note["method"] = method
            self.api("draft", draft, expected=400)
        draft["draft"]["notes"] = [dict(note, id=str(i), method=method, vector=bool(i))
                                    for i, method in enumerate(("ai_bitmap", "ai_vector", "tikz", "mermaid"))]
        notes = draft["draft"]["notes"]
        gap = dict(id="gap", kind="insert_page", page=1, afterPage=0, ver=1, body="Add an appendix")
        notes.append(gap)
        for position in (True, -1, 2, 3, 4.5):
            gap["afterPage"] = position
            self.api("draft", draft, expected=400)
        notes.pop()
        for i in range(3):
            notes.append(dict(gap, afterPage=i, page=max(1, i), id="g" + str(i)))
        self.api("draft", draft)
        self.api("submit", {"id": "combo", "base": 1, "revision": 1})
        result = self.call("wait")["notes"]
        self.assertEqual([n["ai"] for n in result[:4]], [True, True, False, False])
        self.assertEqual([(n["context"]["after_page"], n["context"]["before_page"]) for n in result[4:]],
                         [(None, 1), (1, 2), (2, None)])
        self.assertIn("version-one0", result[5]["context"]["previous"])
        self.assertIn("version-one1", result[5]["context"]["next"])
        figure = self.root / "single.pdf"
        with pymupdf.open() as doc:
            doc.new_page().insert_text((30, 50), "TikZ")
            doc.save(figure)
        candidate = self.call("figure", "--batch", "combo", "--note", "2", "--image", figure)
        self.assertTrue(self.api("figure/" + candidate["candidate"]).startswith(b"\x89PNG"))
        self.api("decision", dict(batch="combo", candidate=candidate["candidate"], choice="accept"))
        approved = self.call("wait")["figures"][0]
        self.assertEqual(Path(approved["vector_file"]).read_bytes(), figure.read_bytes())
        self.assertTrue(Path(approved["image"]).read_bytes().startswith(b"\x89PNG"))

    def test_image_gate_adjustment_and_recovery(self):
        self.queue(image=True)
        self.call("wait")
        args = ("--batch", "batch1", "--source", self.source, "--summary", "Reviewed")
        self.call("publish", *args, fail=True)
        pic = ROOT / "assets" / "logo.png"
        opt = ("--batch", "batch1", "--note", "n1", "--image", pic)
        candidate = self.call("figure", *opt)["candidate"]
        self.assertEqual(self.api("figure/" + candidate), pic.read_bytes())
        self.call("publish", *args, fail=True)
        decision = {"batch": "batch1", "candidate": candidate, "choice": "edit", "message": "Simplify"}
        self.api("decision", decision)
        self.assertEqual(self.call("wait")["figures"][0]["message"], "Simplify")
        self.call("publish", *args, fail=True)
        new = self.call("figure", *opt)["candidate"]
        self.api("decision", decision, expected=409)
        self.api("decision", dict(decision, choice="accept", candidate=new, message=""))
        self.assertEqual(self.call("wait")["figures"][-1]["choice"], "accept")
        self.call("figure", *opt, fail=True)
        self.assertEqual(self.call("publish", *args)["version"], 2)

    def test_validation_and_boundaries(self):
        self.api("state", Authorization="", expected=401)
        self.api("state", Host="example.org", expected=403)
        self.api("draft", self.prepare(), Origin="https://example.org", expected=403)
        self.api("../review.sqlite3", expected=404)
        self.assertNotIn(str(self.root), json.dumps(self.api("state")))
        bad = self.prepare(image=True)
        del bad["draft"]["notes"][0]["vector"]
        self.api("draft", bad, expected=400)
        bad = self.prepare()
        bad["draft"]["notes"][0]["rects"][0][0] = .97
        self.api("draft", bad, expected=400)
        for invalid in ({"key": "2.5"}, {"page": 0}, {"path": [[0, 0]]}, {"source": "/private/file"}):
            bad = self.prepare()
            bad["draft"]["notes"][0].update(invalid)
            self.api("draft", bad, expected=400)
        self.queue()
        self.api("finish", {"base": 1, "revision": 1}, expected=409)
        self.call("wait")
        self.api("finish", {"base": 1, "revision": 1}, expected=409)
        self.call("return", "--batch", "batch1", "--message", "Need context")
        state = self.api("state")
        self.assertEqual(state["draft"]["notes"][0]["body"], "Rewrite")
        self.api("finish", {"base": 1, "revision": 2}, expected=400)
        finished = self.api("finish", {"base": 1, "revision": 2, "keepDraft": True})
        self.assertEqual(finished["draft"], state["draft"])
        self.assertEqual(self.call("wait")["event"], "review.finished")

    def test_delivery_preserves_user_files_and_checks_the_reviewed_pair(self):
        self.call("deliver", fail=True)
        self.output.mkdir()
        existing = self.output / "keep"
        existing.write_text("unrelated work")
        self.api("draft", self.prepare())
        request = {"base": 1, "revision": 1, "keepDraft": True}
        before = self.api("state")
        error = self.api("finish", request, expected=422)
        self.assertNotIn(str(self.root), json.dumps(error))
        self.assertEqual(self.api("state"), before)
        self.assertEqual(self.call("wait", "--timeout", 1)["event"], "waiting")
        self.assertEqual(existing.read_text(), "unrelated work")
        self.output.rename(self.root / "existing")
        state = self.call("status")
        for name in ("editable_snapshot", "pdf"):
            file = Path(state[name])
            good = file.read_bytes()
            file.write_bytes(b"not the reviewed version")
            self.api("finish", request, expected=422)
            self.assertFalse(self.output.exists())
            self.assertEqual(self.api("state"), before)
            file.write_bytes(good)
        self.api("finish", request)
        delivery = self.call("wait")["delivery"]
        self.assertEqual(delivery["pdf_sha"], state["pdf_sha"])
        original = Path(state["editable_snapshot"])
        original.write_bytes(b"not the reviewed version")
        self.call("deliver", "--output", self.root / "other", fail=True)
        self.assertFalse((self.root / "other").exists())
        shutil.copyfile(self.source, original)
        self.assertEqual(self.call("deliver", "--output", self.root / "other")["pdf_sha"], state["pdf_sha"])


class NativePair(unittest.TestCase):
    def check_pair(self, suffix, source, extra=()):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "source"
            project.mkdir()
            main = project / ("main." + suffix)
            main.write_text(source, encoding="utf-8")
            part = project / ("part." + suffix)
            part.write_text("Included material.", encoding="utf-8")
            (project / "personal.txt").write_text("unrelated")
            args = [sys.executable, "-B", str(CLI), "export", "--source", str(main),
                    "--output", str(root / "delivery"), *extra]
            result = subprocess.run(args, encoding="utf-8", capture_output=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stderr[-800:])
            pair = json.loads(result.stdout)
            with ZipFile(pair["editable"]) as sources:
                self.assertEqual(set(sources.namelist()), {main.name, part.name})
                self.assertEqual(sources.read(main.name), main.read_bytes())
            with pymupdf.open(pair["pdf"]) as doc:
                self.assertIn("Included material.", doc[0].get_text())

    @unittest.skipUnless(shutil.which("latexmk") and shutil.which("pdflatex"), "LaTeX not installed")
    def test_tex(self):
        self.check_pair("tex", r"\documentclass{article}\begin{document}\input{part.tex}\end{document}",
                        ("--latex-engine", "pdflatex"))

    @unittest.skipUnless(shutil.which("typst"), "Typst not installed")
    def test_typ(self):
        self.check_pair("typ", '#include "part.typ"')


@unittest.skipUnless(shutil.which("soffice") or shutil.which("libreoffice"), "LibreOffice not installed")
class RevisedContents(unittest.TestCase):
    def test_changed_heading_and_repagination_in_both_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = Document(ROOT / "examples/feedback/revised.docx")
            heading = next(p for p in doc.paragraphs if p.style.name == "Heading 2" and "适用范围" in p.text)
            heading.text = "2.3 适用条件与限制"
            heading.style.paragraph_format.keep_with_next = None  # older built-in draft
            heading.paragraph_format.page_break_before = True
            changed = root / "updated.docx"
            doc.save(changed)
            original = changed.read_bytes()
            result = subprocess.run([sys.executable, "-B", str(CLI), "export", "--source", str(changed),
                                     "--output", str(root / "out")], encoding="utf-8", capture_output=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(changed.read_bytes(), original)
            pair = json.loads(result.stdout)
            new_doc = Document(pair["editable"])
            self.assertTrue(new_doc.styles["Heading 2"].paragraph_format.keep_with_next)
            entry = [p for p in new_doc.paragraphs if p.style.name == "toc 2"][-1]
            self.assertEqual(entry._p.xpath(".//w:t/text()")[0], heading.text)
            self.assertEqual(len(new_doc.comments), len(doc.comments))
            with pymupdf.open(pair["pdf"]) as pdf:
                page = pdf.get_toc()[-1][2]
                self.assertGreaterEqual(page, 5)
                self.assertEqual(entry._p.xpath(".//w:t/text()")[-1], str(page - 2))
                self.assertIn("适用条件与限制", "".join(pdf[1].get_text().split()))


class PageExport(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "requires a private process group")
    def test_stale_preview_stops_its_compiler(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from review_live import run_preview
        with self.assertRaises(InterruptedError):
            run_preview(lambda: True, [sys.executable, "-c", "import time; time.sleep(6)"], timeout=3)

    def test_internal_link_uses_displayed_geometry_and_skips_external_urls(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from review_pages import manifest, snapshot
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pdf = root / "linked.pdf"
            with pymupdf.open() as doc:
                doc.new_page(width=300, height=500)
                doc.new_page(width=400, height=600)
                page = doc[0]
                page.insert_link({"kind": pymupdf.LINK_GOTO, "from": pymupdf.Rect(30, 50, 150, 75),
                                  "page": 1, "to": pymupdf.Point(100, 150)})
                page.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(10, 90, 160, 122),
                                  "uri": "https://example.invalid/external"})
                page.set_rotation(90)
                doc[1].set_rotation(270)
                doc.save(pdf)
            pages = manifest(root, snapshot(root, pdf, None))["pages"]
            self.assertEqual(pages[0]["links"], [[[.85, .1, .05, .4], 2, .25, .75]])
            self.assertEqual(pages[1]["links"], [])

    def test_rotated_pdf_and_page_geometry(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from review_pages import manifest, snapshot
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pdf = root / "portrait.pdf"
            with pymupdf.open() as doc:
                page = doc.new_page(width=360, height=440)
                page.insert_text((24, 42), "Rotated text")
                page.set_rotation(90)
                doc.save(pdf)
            result = manifest(root, snapshot(root, pdf, None))["pages"][0]
            self.assertEqual(result["w"], 440)
            self.assertEqual(result["lines"][0][2], 90)


if __name__ == "__main__":
    unittest.main()
