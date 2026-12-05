"""Admin ads portal — manage platform ads and moderate user ads."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_admin_user_id
from app.models.ads import Ad
from app.schemas.ads import (
    AdCreateRequest,
    AdListResponse,
    AdRejectRequest,
    AdResponse,
    AdStatsResponse,
    AdUpdateRequest,
)

router = APIRouter(prefix="/admin/ads", tags=["Admin - Ads"])


# ── HTML page ────────────────────────────────────────────────────────────────


@router.get("/", response_class=HTMLResponse)
def ads_portal_page():
    with open("templates/admin/ads.html") as f:
        return HTMLResponse(content=f.read())


# ── List ─────────────────────────────────────────────────────────────────────


@router.get("", response_model=AdListResponse)
def list_ads(
    ad_type: Optional[str] = Query(None, description="platform | user"),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    q = db.query(Ad)
    if ad_type:
        q = q.filter(Ad.ad_type == ad_type)
    if status:
        q = q.filter(Ad.status == status)

    total = q.count()
    ads = q.order_by(Ad.created_at.desc()).offset((page - 1) * size).limit(size).all()

    return AdListResponse(
        items=[_serialize(a) for a in ads],
        total=total,
        page=page,
        pages=(total + size - 1) // size,
    )


# ── Create platform ad ────────────────────────────────────────────────────────


@router.post("", response_model=AdResponse)
def create_platform_ad(
    req: AdCreateRequest,
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    ad = Ad(
        created_by=admin_id,
        ad_type="platform",
        title=req.title,
        body=req.body,
        image_url=req.image_url,
        cta_text=req.cta_text,
        cta_url=req.cta_url,
        platforms=req.platforms,
        target_audience=req.target_audience,
        status="draft",
        expires_at=req.expires_at,
    )
    db.add(ad)
    db.commit()
    db.refresh(ad)
    return _serialize(ad)


# ── Update ────────────────────────────────────────────────────────────────────


@router.patch("/{ad_id}", response_model=AdResponse)
def update_ad(
    ad_id: str,
    req: AdUpdateRequest,
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    ad = _get_or_404(db, ad_id)
    if req.title is not None:
        ad.title = req.title
    if req.body is not None:
        ad.body = req.body
    if req.image_url is not None:
        ad.image_url = req.image_url
    if req.cta_text is not None:
        ad.cta_text = req.cta_text
    if req.cta_url is not None:
        ad.cta_url = req.cta_url
    if req.platforms is not None:
        ad.platforms = req.platforms
    if req.target_audience is not None:
        ad.target_audience = req.target_audience
    if req.expires_at is not None:
        ad.expires_at = req.expires_at
    db.commit()
    db.refresh(ad)
    return _serialize(ad)


# ── Lifecycle actions ─────────────────────────────────────────────────────────


@router.post("/{ad_id}/publish")
def publish_ad(
    ad_id: str,
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    ad = _get_or_404(db, ad_id)
    ad.status = "active"
    ad.published_at = datetime.now(timezone.utc)
    ad.reviewed_by = admin_id
    db.commit()
    return {"status": "active", "published_at": ad.published_at.isoformat()}


@router.post("/{ad_id}/pause")
def pause_ad(
    ad_id: str,
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    ad = _get_or_404(db, ad_id)
    ad.status = "paused"
    db.commit()
    return {"status": "paused"}


@router.post("/{ad_id}/reject")
def reject_ad(
    ad_id: str,
    req: AdRejectRequest,
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    ad = _get_or_404(db, ad_id)
    ad.status = "rejected"
    ad.reviewed_by = admin_id
    ad.review_note = req.note
    db.commit()
    return {"status": "rejected"}


@router.delete("/{ad_id}")
def archive_ad(
    ad_id: str,
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    ad = _get_or_404(db, ad_id)
    ad.status = "archived"
    db.commit()
    return {"status": "archived"}


# ── Stats ─────────────────────────────────────────────────────────────────────


@router.get("/stats/summary", response_model=AdStatsResponse)
def ads_stats(
    admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
):
    total = db.query(Ad).count()
    active = db.query(Ad).filter(Ad.status == "active").count()
    pending = db.query(Ad).filter(Ad.status == "draft", Ad.ad_type == "user").count()
    platform = db.query(Ad).filter(Ad.ad_type == "platform").count()
    user_ads = db.query(Ad).filter(Ad.ad_type == "user").count()
    return AdStatsResponse(
        total=total,
        active=active,
        pending_review=pending,
        platform_ads=platform,
        user_ads=user_ads,
    )


# ── Helpers ───────────────────────────────────────────────────────────────────


def _get_or_404(db: Session, ad_id: str) -> Ad:
    ad = db.query(Ad).filter(Ad.id == ad_id).first()
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    return ad


def _serialize(ad: Ad) -> dict:
    return {
        "id": ad.id,
        "ad_type": ad.ad_type,
        "title": ad.title,
        "body": ad.body,
        "image_url": ad.image_url,
        "cta_text": ad.cta_text,
        "cta_url": ad.cta_url,
        "platforms": ad.platforms,
        "target_audience": ad.target_audience,
        "status": ad.status,
        "profile_name": ad.profile_name,
        "is_public": ad.is_public,
        "impressions": ad.impressions,
        "clicks": ad.clicks,
        "review_note": ad.review_note,
        "published_at": ad.published_at.isoformat() if ad.published_at else None,
        "expires_at": ad.expires_at.isoformat() if ad.expires_at else None,
        "created_at": ad.created_at.isoformat() if ad.created_at else None,
        "created_by": ad.created_by,
    }
