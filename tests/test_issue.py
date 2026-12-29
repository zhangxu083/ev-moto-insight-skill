import base64
import io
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
JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsK"
    "CwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQU"
    "FBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCAABAAED"
    "ASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAj/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QA"
    "FQEBAQAAAAAAAAAAAAAAAAAABwn/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCd"
    "AAYqm//Z")
WEBP = base64.b64decode("UklGRhwAAABXRUJQVlA4TA8AAAAvAUAAAAcQ/Y/+ByKi/wEA")
try:
    from PIL import Image, PngImagePlugin, features
except ImportError:
    Image = None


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

    def command(self, command, draft=None, *, compact=False):
        args = [sys.executable, str(SCRIPT), command]
        if draft is not None:
            args.append(str(draft))
        if compact:
            args.append("--compact")
        return args + ["--root", str(self.root)]

    def run_cli(self, command, draft=None, *, succeeds=True, compact=False):
        result = subprocess.run(self.command(command, draft, compact=compact), capture_output=True,
                                encoding="utf-8")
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
        self.assertEqual(result["images"], [{"alt": "仪表图", "path": str(report.parent / "assets/dashboard.png")}])
        self.assertEqual(report.read_bytes(), draft.read_bytes())
        self.assertEqual((report.parent / "assets/dashboard.png").read_bytes(), png())
        self.assertEqual(self.run_cli("publish", draft), {"date": "2027-01-01", "path": str(report),
                                                            "summary": "本期研究摘要", "status": "already_published"})
        self.run_cli("publish", self.draft(title="不同内容"), succeeds=False)
        self.assertEqual(report.read_bytes(), draft.read_bytes())
        issue, = self.history()
        self.assertEqual(issue["covered"], ["product-overview", "route-sync"])
        self.assertEqual(issue["model"], "ninebot-example")
        self.assertEqual(issue["year"], 2027)
        self.assertEqual(issue["path"], str(report))
        self.assertNotIn("images", issue)

    def test_preview_archived_issue(self):
        result = self.run_cli("publish", self.draft())
        (self.root / "2027-01-02").mkdir()
        before = {path: (path.stat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
                  for path in self.root.rglob("*")}
        preview = self.run_cli("preview", "2027-01-01")
        self.assertEqual(preview, {key: result[key] for key in ("date", "path", "summary", "images")})
        after = {path: (path.stat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
                 for path in self.root.rglob("*")}
        self.assertEqual(after, before)

    def test_preview_rejects_invalid_archive(self):
        self.assertIn("date", self.run_cli("preview", "../2027-01-01", succeeds=False))
        self.assertIn("day", self.run_cli("preview", "2027-02-30", succeeds=False))
        self.assertIn("2027-01-01", self.run_cli("preview", "2027-01-01", succeeds=False))
        self.assertFalse(self.root.exists())

        result = self.run_cli("publish", self.draft())
        report = Path(result["path"])
        original = report.read_text(encoding="utf-8")
        image = report.parent / "assets/dashboard.png"
        for changed in (original.replace("2027-01-01", "2027-01-02"),
                        original.replace("assets/dashboard.png", "assets/../dashboard.png")):
            report.write_text(changed, encoding="utf-8")
            self.assertIn("ev-moto-insight:", self.run_cli("preview", "2027-01-01", succeeds=False))
        report.write_text(original, encoding="utf-8")
        image.write_bytes(b"invalid")
        self.assertIn("图片内容损坏", self.run_cli("preview", "2027-01-01", succeeds=False))
        image.unlink()
        self.assertIn("图片缺失", self.run_cli("preview", "2027-01-01", succeeds=False))
        target = self.base / "outside.png"
        target.write_bytes(png())
        try:
            image.symlink_to(target)
        except OSError as error:
            if os.name != "nt" or getattr(error, "winerror", None) not in {5, 1314}:
                raise
        else:
            self.assertIn("路径不安全", self.run_cli("preview", "2027-01-01", succeeds=False))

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
                       {"image": png()[:50] + bytes([png()[50] ^ 1]) + png()[51:]},
                       {"reference": "../dashboard.png"},
                       {"reference": "assets/../dashboard.png"},
                       {"reference": "assets/C:dashboard.png"},
                       {"reference": "assets/dashboard.png:stream.jpg"},
                       {"reference": "assets/CON.png"},
                       {"reference": "https://example.org/dashboard.png"}):
            with self.subTest(kwargs=kwargs):
                self.run_cli("publish", self.draft(**kwargs), succeeds=False)
        draft = self.draft()
        path = draft.parent / "assets/dashboard.png"
        target = self.base / "outside.png"
        target.write_bytes(png())
        path.unlink()
        try:
            path.symlink_to(target)
        except OSError as error:
            if os.name != "nt" or getattr(error, "winerror", None) not in {5, 1314}:
                raise
        else:
            self.run_cli("publish", draft, succeeds=False)
        no_image = self.draft()
        no_image.write_text(no_image.read_text(encoding="utf-8").split("![")[0], encoding="utf-8")
        self.run_cli("publish", no_image, succeeds=False)
        self.assertEqual(self.history(), [])
        self.assertEqual(self.run_cli("publish", self.draft())["status"], "published")

    def test_jpeg_and_webp_decoding(self):
        for name, image in (("photo.jpg", png()), ("photo.jpg", b"\xff\xd8\xffinvalid\xff\xd9"),
                            ("photo.webp", WEBP[:-2])):
            self.run_cli("publish", self.draft(image=image, image_name=name,
                                               reference=f"assets/{name}"), succeeds=False)
        for idx, (name, image) in enumerate((("photo.jpg", JPEG), ("photo.webp", WEBP)), 1):
            draft = self.draft(f"2027-01-0{idx}", model=f"example-{idx}", text=f"研究车型{idx}",
                               image=image, image_name=name, reference=f"assets/{name}")
            result = self.run_cli("publish", draft)
            self.assertEqual((Path(result["path"]).parent / "assets" / name).read_bytes(), image)

    @unittest.skipUnless(Image is not None and features.check("webp"), "Pillow with WebP is required")
    def test_reject_animated_images(self):
        frames = [Image.new("RGB", (10, 10), color) for color in ("red", "blue")]
        for suffix, format_name in ((".png", "PNG"), (".webp", "WEBP")):
            with self.subTest(suffix=suffix):
                output = io.BytesIO()
                frames[0].save(output, format_name, save_all=True, append_images=frames[1:], duration=100)
                name = "animated" + suffix
                self.run_cli("publish", self.draft(image=output.getvalue(), image_name=name,
                                                   reference=f"assets/{name}"), succeeds=False)

    @unittest.skipUnless(Image is not None and features.check("webp"), "Pillow with WebP is required")
    def test_compact_archive(self):
        original = Image.new("RGBA", (128, 96), (200, 2, 50, 120))
        large = io.BytesIO()
        original.save(large, "PNG", compress_level=0)
        draft = self.draft(image=large.getvalue(), text="图片文件名 assets/dashboard.png 保持不变。")
        assets = draft.parent / "assets"
        jpeg = io.BytesIO()
        photo = Image.new("RGB", (128, 96), "red")
        exif = photo.getexif()
        exif[274] = 6
        photo.save(jpeg, "JPEG", exif=exif)
        tiny = io.BytesIO()
        Image.new("RGBA", (1, 1), (200, 2, 50, 20)).save(tiny, "PNG")
        wide = io.BytesIO()
        Image.new("RGB", (16384, 1), "red").save(wide, "PNG")
        for name, image in (("dashboard.jpg", jpeg.getvalue()), ("dashboard.webp", WEBP),
                            ("tiny.png", tiny.getvalue()), ("wide.png", wide.getvalue())):
            (assets / name).write_bytes(image)
        draft_text = draft.read_text(encoding="utf-8") + (
            "![原图](assets/dashboard.webp)\n![照片](assets/dashboard.jpg)\n"
            "![重复](assets/dashboard.png)\n![小图](assets/tiny.png)\n![宽图](assets/wide.png)\n")
        draft_bytes = draft_text.replace("\n", "\r\n").encode("utf-8-sig")
        draft.write_bytes(draft_bytes.replace(b"tags: [research]", b"ev_moto_source_sha256: existing\r\ntags: [research]"))
        self.run_cli("publish", draft, compact=True, succeeds=False)
        self.assertFalse(self.root.exists())
        draft.write_bytes(draft_bytes)

        result = self.run_cli("publish", draft, compact=True)
        self.assertEqual(result["status"], "published")
        report = Path(result["path"])
        archived_assets = report.parent / "assets"
        self.assertEqual(result["images"], [
            {"alt": alt, "path": str(archived_assets / name)}
            for alt, name in (("仪表图", "dashboard-2.webp"), ("原图", "dashboard.webp"),
                              ("照片", "dashboard-3.webp"), ("小图", "tiny.png"), ("宽图", "wide.png"))
        ])
        self.assertEqual(self.run_cli("preview", "2027-01-01")["images"], result["images"])
        archived = report.read_bytes()
        self.assertEqual(draft.read_bytes(), draft_bytes)
        self.assertEqual((assets / "dashboard.png").read_bytes(), large.getvalue())
        lines = archived.decode("utf-8-sig").splitlines(keepends=True)
        source_hash, = [line for line in lines if line.startswith("ev_moto_source_sha256: ")]
        self.assertRegex(source_hash, r"^ev_moto_source_sha256: [a-f0-9]{64}\r\n$")
        expected = draft_bytes.replace("![仪表图](assets/dashboard.png)".encode(),
                                       "![仪表图](assets/dashboard-2.webp)".encode())
        expected = expected.replace("![重复](assets/dashboard.png)".encode(),
                                    "![重复](assets/dashboard-2.webp)".encode())
        expected = expected.replace(b"](assets/dashboard.jpg)", b"](assets/dashboard-3.webp)")
        self.assertEqual(archived.replace(source_hash.encode(), b""), expected)
        self.assertEqual(set(path.name for path in archived_assets.iterdir()),
                         {"dashboard.webp", "dashboard-2.webp", "dashboard-3.webp", "tiny.png", "wide.png"})
        for name, image in (("dashboard.webp", WEBP), ("tiny.png", tiny.getvalue()),
                            ("wide.png", wide.getvalue())):
            self.assertEqual((archived_assets / name).read_bytes(), image)
        converted = archived_assets / "dashboard-2.webp"
        self.assertLess(converted.stat().st_size, len(large.getvalue()))
        with Image.open(converted) as decoded:
            decoded.load()
            self.assertEqual(decoded.size, original.size)
            self.assertEqual(decoded.getpixel((0, 0))[3], 120)
        converted = archived_assets / "dashboard-3.webp"
        self.assertLess(converted.stat().st_size, len(jpeg.getvalue()))
        with Image.open(converted) as decoded:
            decoded.load()
            self.assertEqual(decoded.size, (96, 128))
            self.assertEqual(decoded.getexif().get(274, 1), 1)
        self.assertEqual(self.run_cli("publish", draft, compact=True), {
            "date": result["date"], "path": result["path"], "summary": result["summary"],
            "status": "already_published"
        })
        self.run_cli("publish", draft, succeeds=False)
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("test", "new source metadata")
        original.save(assets / "dashboard.png", "PNG", pnginfo=metadata, compress_level=0)
        self.run_cli("publish", draft, compact=True, succeeds=False)
        self.assertEqual(report.read_bytes(), archived)
        self.assertEqual(len(self.history()), 1)

    @unittest.skipUnless(Image is not None and features.check("webp"), "Pillow with WebP is required")
    def test_compact_no_image_change(self):
        draft = self.draft(image=WEBP, image_name="dashboard.webp", reference="assets/dashboard.webp")
        result = self.run_cli("publish", draft, compact=True)
        report = Path(result["path"])
        self.assertEqual(report.read_bytes(), draft.read_bytes())
        self.assertEqual((report.parent / "assets/dashboard.webp").read_bytes(), WEBP)
        self.assertEqual(self.run_cli("publish", draft)["status"], "already_published")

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
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
                     for draft in drafts]
        for process in processes:
            process.communicate(timeout=15)
        self.assertEqual(sorted(process.returncode for process in processes), [0, 1])
        issue, = self.history()
        self.assertIn(Path(issue["path"]).read_bytes(), [draft.read_bytes() for draft in drafts])
        expected = {Path(issue["path"]).parent.name}
        if os.name == "nt":
            expected.add(".ev-moto-insight.lock")
        self.assertEqual({path.name for path in self.root.iterdir()}, expected)

    def test_concurrent_publication_across_days(self):
        drafts = [self.draft("2027-01-01"), self.draft("2027-01-02", text="同专题新标题")]
        processes = [subprocess.Popen(self.command("publish", draft),
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
                     for draft in drafts]
        for process in processes:
            process.communicate(timeout=15)
        self.assertEqual(sorted(process.returncode for process in processes), [0, 1])
        issue, = self.history()
        expected = {Path(issue["path"]).parent.name}
        if os.name == "nt":
            expected.add(".ev-moto-insight.lock")
        self.assertEqual({path.name for path in self.root.iterdir()}, expected)


if __name__ == "__main__":
    unittest.main()
