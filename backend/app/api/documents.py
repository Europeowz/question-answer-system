import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func, select

from ..core.config import settings
from ..core.database import async_session
from ..models.document import Document
from ..schemas.document import DocumentListOut, DocumentOut

router = APIRouter(prefix="/documents", tags=["documents"])


class ImageListOut(BaseModel):
    document_id: str
    count: int
    urls: list[str]


@router.get("", response_model=DocumentListOut)
async def list_documents(page: int = 1, per_page: int = 20):
    async with async_session() as session:
        count_q = select(func.count(Document.id))
        total = (await session.execute(count_q)).scalar() or 0

        q = select(Document).order_by(Document.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
        docs = (await session.execute(q)).scalars().all()

        return DocumentListOut(
            data=[DocumentOut.model_validate(d) for d in docs],
            total=total,
        )


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(document_id: str):
    async with async_session() as session:
        doc = await session.get(Document, document_id)
        if not doc:
            raise HTTPException(404, "文档不存在")
        return DocumentOut.model_validate(doc)


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    async with async_session() as session:
        doc = await session.get(Document, document_id)
        if not doc:
            raise HTTPException(404, "文档不存在")

        # Delete file from disk
        try:
            if os.path.exists(doc.file_path):
                os.remove(doc.file_path)
        except OSError:
            pass

        await session.delete(doc)
        await session.commit()

    return {"data": None}


@router.get("/{document_id}/images", response_model=ImageListOut)
async def list_images(document_id: str, page: int | None = None, indexes: str | None = None):
    img_dir = Path(settings.UPLOAD_DIR) / "images" / document_id
    count = 0
    urls = []

    # Parse target image indexes (e.g., "0,2")
    target_indexes: set[int] | None = None
    if indexes:
        try:
            target_indexes = set(int(x.strip()) for x in indexes.split(",") if x.strip())
        except ValueError:
            pass

    if img_dir.exists():
        for f in sorted(img_dir.glob("*.png")):
            name = f.stem  # e.g., "p2_0"
            # Extract image index from filename
            parts = name.rsplit("_", 1)
            if len(parts) == 2:
                try:
                    img_idx = int(parts[1])
                except ValueError:
                    img_idx = None
            else:
                img_idx = None

            # Filter by specific indexes (AI-assigned per question)
            if target_indexes is not None and img_idx is not None:
                if img_idx not in target_indexes:
                    continue

            # Fallback: filter by page
            if target_indexes is None and page is not None:
                if not name.startswith(f"p{page}_"):
                    continue

            count += 1
            urls.append(f"/api/documents/{document_id}/images/{name}")
    return ImageListOut(document_id=document_id, count=count, urls=urls)


@router.get("/{document_id}/images/{name}")
async def get_image(document_id: str, name: str):
    img_path = Path(settings.UPLOAD_DIR) / "images" / document_id / f"{name}.png"
    if not img_path.exists():
        raise HTTPException(404, "图片不存在")
    return FileResponse(img_path, media_type="image/png")
