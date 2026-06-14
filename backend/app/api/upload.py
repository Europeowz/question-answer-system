import asyncio
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlalchemy import select

from ..core.config import settings
from ..core.database import async_session
from ..models.document import Document
from ..schemas.document import DocumentOut
from ..services.pipeline import process_document
from ..services.doc_parser import extract_text as doc_extract  # for libreoffice check

router = APIRouter(tags=["upload"])

ALLOWED_EXTENSIONS = {".doc", ".docx", ".ppt", ".pptx", ".pdf", ".png", ".jpg", ".jpeg"}
ALLOWED_MIMETYPES = {
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-powerpoint",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/pdf",
    "application/octet-stream",  # Some .doc files report this
}


def validate_file(filename: str, content_type: str | None) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"不支持的文件类型: {ext}，仅支持 doc, docx, ppt, pptx, pdf")
    if content_type and content_type not in ALLOWED_MIMETYPES and content_type != "application/octet-stream":
        # Be lenient with MIME types
        pass
    return ext


@router.post("/upload", response_model=DocumentOut)
async def upload_file(file: UploadFile = File(...)):
    ext = validate_file(file.filename or "unknown", file.content_type)

    # Check libreoffice availability for .doc
    if ext == ".doc":
        import shutil
        if not (shutil.which("soffice") or shutil.which("libreoffice")):
            raise HTTPException(
                400,
                "处理 .doc 文件需要安装 LibreOffice。请从 https://www.libreoffice.org/ 下载安装。"
            )

    # Validate file size
    contents = await file.read()
    if len(contents) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(400, f"文件大小超过 {settings.MAX_FILE_SIZE_MB}MB 限制")

    # Save file
    stored_name = f"{uuid.uuid4()}{ext}"
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / stored_name

    with open(file_path, "wb") as f:
        f.write(contents)

    # Create document record
    doc = Document(
        original_name=file.filename or "unknown",
        stored_name=stored_name,
        file_type=ext.lstrip("."),
        file_path=str(file_path.absolute()),
        file_size=len(contents),
        status="uploaded",
    )

    async with async_session() as session:
        session.add(doc)
        await session.commit()
        await session.refresh(doc)

        # Trigger background processing (need to pass db session separately)
        doc_id = doc.id
        file_type_str = ext.lstrip(".")
        file_path_str = str(file_path.absolute())

    # Process in background
    asyncio.create_task(_run_pipeline(doc_id, file_path_str, file_type_str))

    return doc


async def _run_pipeline(doc_id: str, file_path: str, file_type: str):
    async with async_session() as session:
        await process_document(doc_id, file_path, file_type, session)


@router.post("/upload/batch", response_model=list[DocumentOut])
async def upload_files(files: list[UploadFile] = File(...)):
    results = []
    for file in files:
        ext = validate_file(file.filename or "unknown", file.content_type)
        contents = await file.read()
        stored_name = f"{uuid.uuid4()}{ext}"
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / stored_name

        with open(file_path, "wb") as f:
            f.write(contents)

        doc = Document(
            original_name=file.filename or "unknown",
            stored_name=stored_name,
            file_type=ext.lstrip("."),
            file_path=str(file_path.absolute()),
            file_size=len(contents),
            status="uploaded",
        )

        async with async_session() as session:
            session.add(doc)
            await session.commit()
            await session.refresh(doc)
            results.append(doc)

        asyncio.create_task(_run_pipeline(doc.id, str(file_path.absolute()), ext.lstrip(".")))

    return results
