#!/usr/bin/env python3
"""Read the issue history and publish one Markdown issue atomically."""

import argparse
import hashlib
import io
import json
import ntpath
import os
import re
import stat
import struct
import subprocess
import sys
import tempfile
import zlib
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path, PureWindowsPath


DEFAULT_ROOT = Path.home() / "KnowledgeBase/02-Wiki/电动两轮车产品研究"
FIELDS = {"date", "model", "market", "year", "topic", "covered", "summary"}
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
IMAGE_PATTERN = re.compile(r"!\[([^\]\n]*)\]\(([^)\n]*)\)")


def archive_path(root, day):
    return root / day / f"两轮车研究-{day}.md"


def scalar(value):
    if value.startswith('"'):
        return json.loads(value)
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def read_document(data):
    text = data.decode("utf-8-sig")
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("报告必须以 --- 分隔的 frontmatter 开头")
    end = lines.index("---", 1)
    values = {}
    for line in lines[1:end]:
        match = re.match(r"^([a-zA-Z_][a-zA-Z0-9_-]*):\s*(.*)$", line)
        if match and match[1] in FIELDS | {"update"}:
            if match[1] in values:
                raise ValueError(f"frontmatter 字段重复：{match[1]}")
            values[match[1]] = match[2].strip()
    if FIELDS - values.keys():
        raise ValueError("缺少 frontmatter 字段：" + ", ".join(sorted(FIELDS - values.keys())))

    covered = json.loads(values.pop("covered"))
    metadata = {key: scalar(value) for key, value in values.items()}
    if any(not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value
           for value in metadata.values()):
        raise ValueError("frontmatter 字段必须是非空单行字符串")
    if not DATE_PATTERN.fullmatch(metadata["date"]):
        raise ValueError("date 必须为 YYYY-MM-DD")
    date.fromisoformat(metadata["date"])
    for key in ("model", "topic"):
        if not SLUG_PATTERN.fullmatch(metadata[key]):
            raise ValueError(f"{key} 必须为小写英文、数字和连字符组成的稳定标识")
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", metadata["market"]):
        raise ValueError("market 必须为市场标识，例如 CN、EU")
    metadata["market"] = metadata["market"].upper()
    if not re.fullmatch(r"\d{4}", metadata["year"]):
        raise ValueError("year 必须为四位年款")
    metadata["year"] = int(metadata["year"])
    if (not isinstance(covered, list) or not covered or
            any(not isinstance(item, str) or not item.strip() for item in covered)):
        raise ValueError("covered 必须是非空 JSON 字符串数组")
    metadata["covered"] = [item.strip().casefold() for item in covered]
    if len(set(metadata["covered"])) != len(covered):
        raise ValueError("covered 中有重复要点")
    body = "\n".join(lines[end + 1:]).strip()
    if not body:
        raise ValueError("报告正文为空")
    return metadata, body


def is_link(path):
    return path.is_symlink() or (os.name == "nt" and path.exists() and
                                 path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def read_archived_issue(root, day):
    report = archive_path(root, day)
    if is_link(report.parent) or is_link(report) or not report.is_file():
        raise ValueError(f"日期目录缺少有效归档报告：{report.parent}")
    metadata, body = read_document(report.read_bytes())
    if metadata["date"] != day:
        raise ValueError(f"报告日期与目录不一致：{report}")
    metadata["path"] = str(report)
    return metadata, body


def read_history(root):
    issues = []
    if not root.exists():
        return issues
    for folder in sorted(root.iterdir()):
        if not DATE_PATTERN.fullmatch(folder.name):
            continue
        issues.append(read_archived_issue(root, folder.name))
    return issues


def image_valid(data, suffix):
    if suffix == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or not data.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
            return False
        position = 8
        while position + 12 <= len(data):
            if data[position + 4:position + 8] in {b"acTL", b"fcTL", b"fdAT"}:
                return False
            end = position + int.from_bytes(data[position:position + 4], "big") + 12
            if (end > len(data) or zlib.crc32(data[position + 4:end - 4]) !=
                    int.from_bytes(data[end - 4:end], "big")):
                return False
            position = end
        if position != len(data):
            return False
        expected = "PNG"
    elif suffix in {".jpg", ".jpeg"}:
        if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
            return False
        expected = "JPEG"
    elif suffix == ".webp":
        if (data[:4] != b"RIFF" or data[8:12] != b"WEBP" or
                int.from_bytes(data[4:8], "little") + 8 != len(data)):
            return False
        if data[12:16] == b"VP8X" and len(data) > 20 and data[20] & 2:
            return False
        expected = "WEBP"
    else:
        return False

    try:
        from PIL import Image
    except ImportError:
        if sys.platform != "darwin" or not Path("/usr/bin/sips").is_file():
            raise ValueError("图片校验需要 Pillow，请运行 python -m pip install -r requirements.txt")
    else:
        try:
            with Image.open(io.BytesIO(data)) as image:
                if image.format != expected or getattr(image, "is_animated", False):
                    return False
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                image.load()
            return True
        except (OSError, ValueError, SyntaxError, EOFError, struct.error, Image.DecompressionBombError):
            return False

    with tempfile.TemporaryDirectory() as temporary:
        source = Path(temporary) / f"source{suffix}"
        decoded = Path(temporary) / "decoded.tiff"
        source.write_bytes(data)
        result = subprocess.run(["/usr/bin/sips", "-s", "format", "tiff", str(source),
                                 "--out", str(decoded)], capture_output=True)
        return result.returncode == 0 and decoded.is_file() and decoded.stat().st_size > 0


def read_images(body, assets):
    matches = IMAGE_PATTERN.findall(body)
    if not matches or len(matches) != body.count("!["):
        raise ValueError("正文至少需要一张 Markdown 本地图片，格式为 ![描述](assets/文件名.jpg)")
    if is_link(assets) or not assets.is_dir():
        raise ValueError(f"缺少 assets 目录或目录是符号链接：{assets}")
    images = {}
    filenames = set()
    for alt, reference in matches:
        if not alt.strip() or not re.fullmatch(r'assets/[^/\\%\s():<>"|?*\x00-\x1f]+', reference):
            raise ValueError(f"图片必须使用 assets 下的本地文件及非空描述：{reference}")
        name = reference[len("assets/"):]
        if name in images:
            continue
        reserved = ntpath.isreserved(name) if hasattr(ntpath, "isreserved") else PureWindowsPath(name).is_reserved()
        if reserved or name.casefold() in filenames:
            raise ValueError(f"图片文件名不安全或重复：{reference}")
        filenames.add(name.casefold())
        image = assets / name
        if is_link(image) or not image.is_file():
            raise ValueError(f"图片缺失或路径不安全：{reference}")
        content = image.read_bytes()
        if not image_valid(content, image.suffix.lower()):
            raise ValueError(f"图片内容损坏或与扩展名不符：{reference}")
        images[name] = content
    return images


def image_entries(body, report):
    entries = {}
    for alt, reference in IMAGE_PATTERN.findall(body):
        entries.setdefault(reference, {"alt": alt, "path": str(report.parent / reference)})
    return list(entries.values())


def preview(root, day):
    if not DATE_PATTERN.fullmatch(day):
        raise ValueError("date 必须为 YYYY-MM-DD")
    date.fromisoformat(day)
    metadata, body = read_archived_issue(root, day)
    report = Path(metadata["path"])
    read_images(body, report.parent / "assets")
    return {"date": day, "path": metadata["path"], "summary": metadata["summary"],
            "images": image_entries(body, report)}


def comparable_body(body):
    without_title = re.sub(r"(?m)^#\s+[^\n]+\n?", "", body, count=1)
    return " ".join(IMAGE_PATTERN.sub("", without_title).split())


def check_duplicate(metadata, body, issues):
    content = comparable_body(body)
    for prior, prior_body in issues:
        if comparable_body(prior_body) == content:
            raise ValueError(f"正文与已归档报告重复：{prior['path']}")
        if any(prior[key] != metadata[key] for key in ("model", "market", "year")):
            continue
        repeated = set(prior["covered"]) & set(metadata["covered"])
        if repeated:
            raise ValueError(f"已讲要点重复（{', '.join(sorted(repeated))}）：{prior['path']}")
        if prior["topic"] == metadata["topic"] and not metadata.get("update"):
            raise ValueError(f"专题已归档，重访需要 update 和新的 covered：{prior['path']}")


def compact_archive(data, images):
    try:
        from PIL import Image, ImageOps, features
        if not features.check("webp"):
            raise ImportError
    except ImportError:
        raise ValueError("--compact 需要支持 WebP 的 Pillow，请运行 python -m pip install -r requirements.txt") from None

    reserved = {name.casefold() for name in images}
    compacted = {}
    renamed = {}
    for name, content in images.items():
        path = Path(name)
        if path.suffix.lower() == ".webp":
            compacted[name] = content
            continue
        try:
            with Image.open(io.BytesIO(content)) as image:
                if max(image.size) > 16383:
                    compacted[name] = content
                    continue
                oriented = ImageOps.exif_transpose(image)
                output = io.BytesIO()
                oriented.save(output, "WEBP", quality=88, exif=oriented.info.get("exif", b""),
                              icc_profile=oriented.info.get("icc_profile", b""))
        except (OSError, ValueError, OverflowError) as error:
            raise ValueError(f"图片无法压缩：{name} ({error})") from None
        replacement = output.getvalue()
        if len(replacement) >= len(content):
            compacted[name] = content
            continue
        candidate = path.with_suffix(".webp").name
        number = 2
        while candidate.casefold() in reserved:
            candidate = f"{path.stem}-{number}.webp"
            number += 1
        reserved.add(candidate.casefold())
        renamed[name] = candidate
        compacted[candidate] = replacement

    if not renamed:
        return data, images
    digest = hashlib.sha256(data)
    for name in sorted(images):
        digest.update(hashlib.sha256(images[name]).digest())
    lines = data.decode("utf-8").splitlines(keepends=True)
    end = next(i for i, line in enumerate(lines[1:], 1) if line.splitlines() == ["---"])
    header = "".join(lines[:end])
    if any(re.match(r"""^["']?ev_moto_source_sha256["']?\s*:""", line) for line in lines[1:end]):
        raise ValueError("草稿不能包含 ev_moto_source_sha256 字段")
    newline = lines[end][3:]
    header += f"ev_moto_source_sha256: {digest.hexdigest()}{newline}"
    body = "".join(lines[end + 1:])

    def replace(match):
        name = match[2][len("assets/"):]
        return f"![{match[1]}](assets/{renamed.get(name, name)})"

    report = header + lines[end] + IMAGE_PATTERN.sub(replace, body)
    return report.encode("utf-8"), compacted


@contextmanager
def archive_lock(root):
    if os.name == "nt":
        import msvcrt
        lock = root / ".ev-moto-insight.lock"
        if is_link(lock):
            raise ValueError(f"归档锁路径不安全：{lock}")
        with lock.open("a+b") as file:
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
        return

    import fcntl
    directory = os.open(root, os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        yield
    finally:
        os.close(directory)


def publish(root, draft, compact=False):
    data = draft.read_bytes()
    metadata, body = read_document(data)
    images = read_images(body, draft.parent / "assets")
    if compact:
        data, images = compact_archive(data, images)
        _, body = read_document(data)
    root.mkdir(parents=True, exist_ok=True)
    report = archive_path(root, metadata["date"])
    result = {"date": metadata["date"], "path": str(report), "summary": metadata["summary"]}
    with archive_lock(root):
        issues = read_history(root)
        if report.parent.exists() or is_link(report.parent):
            if (report.is_file() and report.read_bytes() == data and
                    read_images(body, report.parent / "assets") == images):
                return {**result, "status": "already_published"}
            raise ValueError(f"该日期已有归档，拒绝覆盖：{report}")
        check_duplicate(metadata, body, issues)
        with tempfile.TemporaryDirectory(prefix=".ev-moto-insight-", dir=root) as temporary:
            stage = Path(temporary)
            (stage / "assets").mkdir()
            (stage / report.name).write_bytes(data)
            for name, content in images.items():
                (stage / "assets" / name).write_bytes(content)
            stage.rename(report.parent)
        return {**result, "status": "published", "images": image_entries(body, report)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    history = commands.add_parser("history")
    history.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    inspection = commands.add_parser("preview")
    inspection.add_argument("date")
    inspection.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    publication = commands.add_parser("publish")
    publication.add_argument("draft", type=Path)
    publication.add_argument("--compact", action="store_true", help="将图片转换为更小的 WebP 文件")
    publication.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    try:
        if args.command == "history":
            result = {"date": datetime.now(timezone(timedelta(hours=8))).date().isoformat(),
                      "issues": [issue for issue, _ in read_history(root)]}
        elif args.command == "preview":
            result = preview(root, args.date)
        else:
            result = publish(root, args.draft.expanduser(), args.compact)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        print(f"ev-moto-insight: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
