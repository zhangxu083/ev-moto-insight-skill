import base64
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "issue.py"


def png():
    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload +
                struct.pack(">I", zlib.crc32(kind + payload)))

    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))


class IssueTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "vault"
        self.addCleanup(self.temp.cleanup)

    def draft(self, day="2027-01-01", *, model="ninebot-example", market="CN", year=2027,
              topic="navigation", covered=("product-overview", "route-sync"), update=None,
              title="首期", text="导航请求由手机发送。", image=png(),
              reference="assets/dashboard.png", image_name="dashboard.png"):
        folder = Path(tempfile.mkdtemp(dir=self.base))
        path = folder / "draft.md"
        asset = folder / "assets"
        asset.mkdir()
        if image is not None:
            (asset / image_name).write_bytes(image)
        update_line = f"update: {update}\n" if update else ""
        path.write_text(
            f"---\ndate: {day}\nmodel: {model}\nmarket: {market}\nyear: {year}\n"
            f"topic: {topic}\ncovered: {json.dumps(covered)}\nsummary: \"本期研究摘要\"\n"
            f"{update_line}tags: [research]\n---\n# {title}\n\n{text}\n\n"
            f"![仪表图]({reference})\n", encoding="utf-8")
        return path

    def command(self, command, draft=None):
        args = [sys.executable, str(SCRIPT), command]
        if draft is not None:
            args.append(str(draft))
        return args + ["--root", str(self.root)]

    def run_cli(self, command, draft=None, *, succeeds=True):
        result = subprocess.run(self.command(command, draft), capture_output=True, text=True)
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        return result.stderr

    def history(self):
        return self.run_cli("history")["issues"]

    def test_archive_history_and_same_day(self):
        initial = self.run_cli("history")
        self.assertRegex(initial["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(initial["issues"], [])
        self.assertFalse(self.root.exists())

        draft = self.draft()
        result = self.run_cli("publish", draft)
        self.assertEqual(result["status"], "published")
        report = self.root / "2027-01-01/两轮车研究-2027-01-01.md"
        self.assertEqual(result["path"], str(report))
        self.assertEqual(result["summary"], "本期研究摘要")
        self.assertEqual(report.read_bytes(), draft.read_bytes())
        self.assertEqual((report.parent / "assets/dashboard.png").read_bytes(), png())
        self.assertEqual(self.run_cli("publish", draft)["status"], "already_published")
        self.run_cli("publish", self.draft(title="不同内容"), succeeds=False)
        self.assertEqual(report.read_bytes(), draft.read_bytes())
        issue, = self.history()
        self.assertEqual(issue["covered"], ["product-overview", "route-sync"])
        self.assertEqual(issue["model"], "ninebot-example")
        self.assertEqual(issue["year"], 2027)
        self.assertEqual(issue["path"], str(report))

    def test_publish_unicode_path_and_utf8_output(self):
        self.root = self.base / "研究归档"
        name = "仪表.png"
        draft = self.draft(image_name=name, reference=f"assets/{name}")
        result = subprocess.run(self.command("publish", draft), capture_output=True,
                                env={**os.environ, "PYTHONIOENCODING": "ascii"})
        self.assertEqual(result.returncode, 0, result.stderr)
        report = Path(json.loads(result.stdout.decode("utf-8"))["path"])
        self.assertEqual(report.parent.parent, self.root)
        self.assertEqual((report.parent / "assets" / name).read_bytes(), png())

    def test_topic_and_covered_history(self):
        self.run_cli("publish", self.draft())
        self.run_cli("publish", self.draft("2027-01-02", title="改标题", text="导航流程重写"),
                     succeeds=False)
        self.run_cli("publish", self.draft("2027-01-02", topic="new-title", title="改标题",
                                           covered=("relabelled",)), succeeds=False)
        self.run_cli("publish", self.draft("2027-01-02", topic="ota", covered=("product-overview",),
                                           text="OTA 场景"), succeeds=False)
        self.run_cli("publish", self.draft("2027-01-02", covered=("new-fact",),
                                           text="导航增加新功能"), succeeds=False)
        self.run_cli("publish", self.draft("2027-01-02", topic="ota", covered=("rollback",),
                                           text="更新失败回滚"))
        result = self.run_cli("publish", self.draft("2027-01-03", covered=("offline-route-v2",),
                                                   update="官方新版本增加离线能力，见公告",
                                                   text="官方新版本提供离线路线缓存"))
        self.assertEqual(result["status"], "published")
        self.run_cli("publish", self.draft("2027-01-04", model="niu-example", text="小牛导航"))
        self.run_cli("publish", self.draft("2027-01-05", market="EU", text="欧版导航说明"))
        self.assertEqual(len(self.history()), 5)

    def test_images_and_path_safety(self):
        for kwargs in ({"image": None}, {"image": b"<html>404</html>"},
                       {"image": png()[:-4]}, {"image": png()[:45] + png()[-12:]},
                       {"reference": "../dashboard.png"},
                       {"reference": "assets/../dashboard.png"},
                       {"reference": "https://example.org/dashboard.png"}):
            with self.subTest(kwargs=kwargs):
                self.run_cli("publish", self.draft(**kwargs), succeeds=False)
        draft = self.draft()
        path = draft.parent / "assets/dashboard.png"
        target = self.base / "outside.png"
        target.write_bytes(png())
        path.unlink()
        path.symlink_to(target)
        self.run_cli("publish", draft, succeeds=False)
        no_image = self.draft()
        no_image.write_text(no_image.read_text().split("![")[0], encoding="utf-8")
        self.run_cli("publish", no_image, succeeds=False)
        self.assertEqual(self.history(), [])
        self.assertEqual(self.run_cli("publish", self.draft())["status"], "published")

    def test_jpeg_and_webp_decoding(self):
        source = self.base / "source.png"
        jpeg = self.base / "photo.jpg"
        source.write_bytes(png())
        result = subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", str(source),
                                 "--out", str(jpeg)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        webp = base64.b64decode("UklGRhwAAABXRUJQVlA4TA8AAAAvAUAAAAcQ/Y/+ByKi/wEA")
        for name, image in (("photo.jpg", png()), ("photo.jpg", b"\xff\xd8\xffinvalid\xff\xd9"),
                            ("photo.webp", webp[:-2])):
            self.run_cli("publish", self.draft(image=image, image_name=name,
                                               reference=f"assets/{name}"), succeeds=False)
        for idx, (name, image) in enumerate((("photo.jpg", jpeg.read_bytes()), ("photo.webp", webp)), 1):
            draft = self.draft(f"2027-01-0{idx}", model=f"example-{idx}", text=f"研究车型{idx}",
                               image=image, image_name=name, reference=f"assets/{name}")
            result = self.run_cli("publish", draft)
            self.assertEqual((Path(result["path"]).parent / "assets" / name).read_bytes(), image)

    def test_title_image_link_and_model_id_do_not_hide_duplicate(self):
        self.run_cli("publish", self.draft())
        draft = self.draft("2027-01-02", model="another-model", topic="app-nav",
                           covered=("another-point",), title="不同车型标题",
                           image_name="other.png", reference="assets/other.png")
        self.run_cli("publish", draft, succeeds=False)
        with draft.open("a", encoding="utf-8") as output:
            output.write("本车型断连后弹出重连提示。\n")
        self.assertEqual(self.run_cli("publish", draft)["status"], "published")

    def test_concurrent_publication_same_day(self):
        drafts = [self.draft(title="A"), self.draft(title="B")]
        processes = [subprocess.Popen(self.command("publish", draft),
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for draft in drafts]
        for process in processes:
            process.communicate(timeout=15)
        self.assertEqual(sorted(process.returncode for process in processes), [0, 1])
        issue, = self.history()
        self.assertIn(Path(issue["path"]).read_bytes(), [draft.read_bytes() for draft in drafts])
        self.assertEqual(len(list(self.root.iterdir())), 1)

    def test_concurrent_publication_across_days(self):
        drafts = [self.draft("2027-01-01"), self.draft("2027-01-02", text="同专题新标题")]
        processes = [subprocess.Popen(self.command("publish", draft),
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for draft in drafts]
        for process in processes:
            process.communicate(timeout=15)
        self.assertEqual(sorted(process.returncode for process in processes), [0, 1])
        self.assertEqual(len(self.history()), 1)


if __name__ == "__main__":
    unittest.main()
