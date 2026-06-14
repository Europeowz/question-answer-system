import shutil
import subprocess
import tempfile
from pathlib import Path

from .shared_types import Paragraph


def extract_text(file_path: str) -> list[Paragraph]:
    libreoffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not libreoffice:
        raise RuntimeError("需要安装 LibreOffice 来处理 .doc 文件，请从 https://www.libreoffice.org/ 下载安装")

    with tempfile.TemporaryDirectory() as tmpdir:
        result = subprocess.run(
            [libreoffice, "--headless", "--convert-to", "docx", "--outdir", tmpdir, file_path],
            timeout=60,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(f"LibreOffice 转换失败: {result.stderr}")

        converted = list(Path(tmpdir).glob("*.docx"))
        if not converted:
            raise RuntimeError("LibreOffice 转换后未找到输出文件")

        from .docx_parser import extract_text as docx_extract
        return docx_extract(str(converted[0]))
