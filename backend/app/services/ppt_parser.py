import shutil
import subprocess
import tempfile
from pathlib import Path

from pptx import Presentation as PptxPresentation
from pptx.exc import PackageNotFoundError

from .shared_types import Paragraph


def extract_text(file_path: str) -> list[Paragraph]:
    # Strategy 1: Try python-pptx (works for .pptx OOXML format)
    try:
        return _extract_with_pptx(file_path)
    except (PackageNotFoundError, ValueError, KeyError) as e:
        # Likely old .ppt binary format — try LibreOffice conversion
        return _extract_via_libreoffice(file_path, str(e))
    except Exception as e:
        # For any unexpected error, try LibreOffice as fallback
        try:
            return _extract_via_libreoffice(file_path, str(e))
        except Exception:
            raise RuntimeError(
                f"无法解析 PPT 文件: {e}。"
                f"如果文件是旧版 .ppt 格式，请安装 LibreOffice (https://www.libreoffice.org/) 或手动转换为 .pptx。"
            ) from e


def _extract_with_pptx(file_path: str) -> list[Paragraph]:
    prs = PptxPresentation(file_path)
    paragraphs = []
    for slide in prs.slides:
        for shape in slide.shapes:
            try:
                if not shape.has_text_frame:
                    continue
                tf = shape.text_frame
                if tf is None:
                    continue
                for p in tf.paragraphs:
                    text = p.text.strip()
                    if not text:
                        continue
                    level = p.level if p.level else 0
                    style = "heading" if level == 0 else "body"
                    paragraphs.append(Paragraph(text=text, style=style))
            except Exception:
                continue
    return paragraphs


def _extract_via_libreoffice(file_path: str, original_error: str) -> list[Paragraph]:
    libreoffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not libreoffice:
        raise RuntimeError(
            f"无法解析此 PPT 文件（{original_error}）。"
            f"文件可能是旧版 .ppt 格式，需要安装 LibreOffice 来转换。"
            f"请从 https://www.libreoffice.org/ 下载安装，或将文件另存为 .pptx 格式。"
        )

    with tempfile.TemporaryDirectory() as tmpdir:
        result = subprocess.run(
            [libreoffice, "--headless", "--convert-to", "pptx", "--outdir", tmpdir, file_path],
            timeout=120,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"LibreOffice 转换失败: {result.stderr.strip() or result.stdout.strip()}"
            )

        converted = list(Path(tmpdir).glob("*.pptx"))
        if not converted:
            raise RuntimeError("LibreOffice 转换后未找到输出文件")

        return _extract_with_pptx(str(converted[0]))
