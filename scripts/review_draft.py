"""Render a trusted working draft without compiling or publishing the report."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import shutil
import tempfile

from review_session import pack, require
from review_setup import MAX_FILE, project_file

IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".pdf"}


def preview_image(source, target):
    from PIL import Image, ImageOps

    require(source.stat().st_size <= MAX_FILE, "插图文件过大")
    if source.suffix.lower() in (".pdf", ".svg"):
        from vector_figure import vector_assets
        _, data = vector_assets(source)
        source = BytesIO(data)
    with Image.open(source) as image:
        require(image.format in ("PNG", "JPEG", "WEBP") and image.width * image.height <= 40_000_000)
        image.thumbnail((1800, 1800))
        image = ImageOps.exif_transpose(image).convert("RGBA")
        image.info.clear()
        image.save(target, "PNG")
        return image.size


def sketch(root, source, project):
    from build_report import HeadingNumbering, formal_figure_caption, parse_tokens

    folder = Path(tempfile.mkdtemp(prefix="draft-", dir=root))
    try:
        if source.suffix.lower() in IMAGES:
            require(source.stat().st_size <= MAX_FILE)
            if source.suffix.lower() == ".pdf":
                import pymupdf
                with pymupdf.open(source) as doc:
                    require(doc.is_pdf and not doc.needs_pass and doc.page_count)
                    count = min(3, doc.page_count)
                    for index in range(count):
                        page = doc[index]
                        scale = 1800 / max(page.rect.width, page.rect.height)
                        page.get_pixmap(matrix=pymupdf.Matrix(scale, scale)).save(str(folder / f"page-{index+1}.png"))
            else:
                preview_image(source, folder / "page-1.png")
                count = 1
            (folder / "pages.json").write_text(pack({"sample": count}), encoding="utf-8")
            return {"dir": folder.name, "count": count}
        require(source.stat().st_size <= 1024 * 1024, "草稿限 1 MB")
        tokens = parse_tokens(source.read_text(encoding="utf-8-sig"))
        require(0 < len(tokens) <= 5000 and sum(k == "figure" for k, _ in tokens) <= 80)
        numbers = HeadingNumbering()
        figures = tables = count = 0
        blocks = []
        for kind, value in tokens:
            if kind == "h1":
                figures = tables = 0
            if kind in ("h1", "h2", "h3"):
                value = numbers.format(value, int(kind[1]))
            elif kind == "figure":
                figures += 1
                caption = formal_figure_caption(value["caption"], max(1, numbers.chapter), figures)
                path = Path(value["path"])
                width = value["width_cm"]
                value = {"caption": caption, "width": width if 0 < width <= 21 else 13.8}
                require(not path.is_absolute() and not path.drive and not path.root and
                        not any(p.startswith(".") or ":" in p for p in path.parts), "只允许项目相对路径")
                if (project / path).exists():
                    asset = project_file(project, str(path), root)
                    require(asset.suffix.lower() in IMAGES)
                    count += 1
                    value["size"] = preview_image(asset, folder / f"page-{count}.png")
                    value["image"] = count
            elif kind == "table" and value["caption"]:
                tables += 1
                value["caption"] = f"表{max(1, numbers.chapter)}.{tables} {value['caption']}"
            blocks.append((kind, value))
        (folder / "pages.json").write_text(pack({"blocks": blocks}), encoding="utf-8")
        return {"dir": folder.name, "count": count}
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
