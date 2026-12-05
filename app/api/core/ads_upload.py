"""Image upload endpoints for ads."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_admin_user_id, get_current_user_id
from app.schemas.ads import ImageUploadResponse

router = APIRouter(prefix="/api/ads", tags=["Ads"])
settings = get_settings()


@router.post("/upload-image", response_model=ImageUploadResponse)
async def upload_ad_image_user(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Upload ad image (user endpoint)."""
    return await _upload_image(file, settings)


@router.post("/admin/upload-image", response_model=ImageUploadResponse)
async def upload_ad_image_admin(
    file: UploadFile = File(...),
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    """Upload ad image (admin endpoint)."""
    return await _upload_image(file, settings)


async def _upload_image(file: UploadFile, settings) -> ImageUploadResponse:
    """Validate and save image file."""

    # Validate MIME type
    allowed_types = settings.ad_image_allowed_types.split(",")
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"File type not allowed. Allowed: {', '.join(allowed_types)}")

    # Read file and check size
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)

    if size_mb > settings.max_ad_image_size_mb:
        raise HTTPException(status_code=400, detail=f"File too large. Max: {settings.max_ad_image_size_mb} MB")

    # Generate filename (UUID-based, no path traversal)
    ext = _get_extension(file.content_type)
    filename = f"{uuid.uuid4()}.{ext}"

    # Create upload directory if needed
    upload_dir = Path(settings.upload_dir) / "ads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    # Save file
    filepath = upload_dir / filename
    with open(filepath, "wb") as f:
        f.write(content)

    # Return relative URL
    relative_url = f"/uploads/ads/{filename}"

    return ImageUploadResponse(url=relative_url, filename=filename, size_bytes=len(content))


def _get_extension(content_type: str) -> str:
    """Get file extension from MIME type."""
    mapping = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }
    return mapping.get(content_type, "jpg")
