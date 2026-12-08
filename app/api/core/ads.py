"""User-facing ads endpoints — personal ad creation and public ad feed."""

from typing import Optional  # noqa: F401

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.models.ads import Ad
from app.schemas.ads import AdCreateRequest, AdListResponse, AdResponse, AdUpdateRequest

router = APIRouter(prefix="/api/ads", tags=["Ads"])


# ── Public feed (active ads visible to everyone) ──────────────────────────────


@router.get("/feed", response_model=AdListResponse)
def public_ad_feed(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Active public ads — platform promos + approved user ads."""
    q = db.query(Ad).filter(Ad.status == "active", Ad.is_public.is_(True)).order_by(Ad.published_at.desc())
    total = q.count()
    ads = q.offset((page - 1) * size).limit(size).all()
    return AdListResponse(
        items=[_serialize(a) for a in ads],
        total=total,
        page=page,
        pages=(total + size - 1) // size,
    )


# ── User creates their own ad ─────────────────────────────────────────────────


@router.post("", response_model=AdResponse)
def create_user_ad(
    req: AdCreateRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Submit a personal/profile ad for admin review."""
    ad = Ad(
        created_by=user_id,
        ad_type="user",
        title=req.title,
        body=req.body,
        profile_name=req.profile_name,
        image_url=req.image_url,
        cta_text=req.cta_text,
        cta_url=req.cta_url,
        platforms=req.platforms,
        target_audience=req.target_audience,
        is_public=req.is_public,
        status="draft",
    )
    db.add(ad)
    db.commit()
    db.refresh(ad)
    return _serialize(ad)


# ── User manages their own ads ────────────────────────────────────────────────


@router.get("/mine")
def my_ads(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    ads = db.query(Ad).filter(Ad.created_by == user_id, Ad.ad_type == "user").order_by(Ad.created_at.desc()).all()
    return {"items": [_serialize(a) for a in ads]}


@router.patch("/{ad_id}", response_model=AdResponse)
def update_my_ad(
    ad_id: str,
    req: AdUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    ad = _own_or_404(db, ad_id, user_id)
    if ad.status == "active":
        raise HTTPException(status_code=400, detail="Pause the ad before editing")

    if req.title is not None:
        ad.title = req.title
    if req.body is not None:
        ad.body = req.body
    if req.profile_name is not None:
        ad.profile_name = req.profile_name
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
    if req.is_public is not None:
        ad.is_public = req.is_public

    if ad.status in ("rejected", "paused"):
        ad.status = "draft"

    db.commit()
    db.refresh(ad)
    return _serialize(ad)


@router.delete("/{ad_id}")
def delete_my_ad(
    ad_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    ad = _own_or_404(db, ad_id, user_id)
    ad.status = "archived"
    db.commit()
    return {"status": "archived"}


# ── Impression / click tracking ───────────────────────────────────────────────


@router.post("/{ad_id}/impression")
def record_impression(ad_id: str, db: Session = Depends(get_db)):
    ad = db.query(Ad).filter(Ad.id == ad_id, Ad.status == "active").first()
    if ad:
        ad.impressions = (ad.impressions or 0) + 1
        db.commit()
    return {"ok": True}


@router.post("/{ad_id}/click")
def record_click(ad_id: str, db: Session = Depends(get_db)):
    ad = db.query(Ad).filter(Ad.id == ad_id, Ad.status == "active").first()
    if ad:
        ad.clicks = (ad.clicks or 0) + 1
        db.commit()
    return {"ok": True}


# ── Helpers ───────────────────────────────────────────────────────────────────


def _own_or_404(db: Session, ad_id: str, user_id: str) -> Ad:
    ad = db.query(Ad).filter(Ad.id == ad_id, Ad.created_by == user_id).first()
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    return ad


def _serialize(ad: Ad) -> dict:
    return {
        "id": ad.id,
        "ad_type": ad.ad_type,
        "title": ad.title,
        "body": ad.body,
        "profile_name": ad.profile_name,
        "image_url": ad.image_url,
        "cta_text": ad.cta_text,
        "cta_url": ad.cta_url,
        "platforms": ad.platforms,
        "target_audience": ad.target_audience,
        "status": ad.status,
        "is_public": ad.is_public,
        "impressions": ad.impressions,
        "clicks": ad.clicks,
        "review_note": ad.review_note,
        "created_by": ad.created_by,
        "published_at": ad.published_at.isoformat() if ad.published_at else None,
        "expires_at": ad.expires_at.isoformat() if ad.expires_at else None,
        "created_at": ad.created_at.isoformat() if ad.created_at else None,
    }
