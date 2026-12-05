"""Pydantic schemas for ads endpoints."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AdCreateRequest(BaseModel):
    """Request schema for creating an ad."""

    title: str = Field(..., min_length=1, max_length=200, description="Ad headline")
    body: str = Field(..., min_length=1, description="Ad body text")
    profile_name: Optional[str] = Field(None, max_length=150, description="Display name")
    image_url: Optional[str] = Field(None, max_length=500, description="Image URL")
    cta_text: Optional[str] = Field(None, max_length=100, description="CTA button text")
    cta_url: Optional[str] = Field(None, max_length=500, description="CTA destination URL")
    platforms: Optional[str] = Field(None, max_length=500, description="Comma-separated platforms")
    target_audience: Optional[str] = Field(None, description="Target audience tags/description")
    expires_at: Optional[datetime] = Field(None, description="Ad expiration time")
    is_public: bool = Field(True, description="Show in public feed")


class AdUpdateRequest(BaseModel):
    """Request schema for updating an ad."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    body: Optional[str] = Field(None, min_length=1)
    profile_name: Optional[str] = Field(None, max_length=150)
    image_url: Optional[str] = Field(None, max_length=500)
    cta_text: Optional[str] = Field(None, max_length=100)
    cta_url: Optional[str] = Field(None, max_length=500)
    platforms: Optional[str] = Field(None, max_length=500)
    target_audience: Optional[str] = Field(None)
    expires_at: Optional[datetime] = Field(None)
    is_public: Optional[bool] = Field(None)


class AdRejectRequest(BaseModel):
    """Request schema for rejecting an ad."""

    note: str = Field(..., min_length=1, max_length=500, description="Rejection reason")


class AdResponse(BaseModel):
    """Response schema for ad data."""

    id: str
    ad_type: str
    title: str
    body: str
    profile_name: Optional[str] = None
    image_url: Optional[str] = None
    cta_text: Optional[str] = None
    cta_url: Optional[str] = None
    platforms: Optional[str] = None
    target_audience: Optional[str] = None
    status: str
    is_public: bool
    impressions: int
    clicks: int
    review_note: Optional[str] = None
    published_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    created_by: Optional[str] = None

    class Config:
        from_attributes = True


class AdListResponse(BaseModel):
    """Response schema for ad list."""

    items: list[AdResponse]
    total: int
    page: int = 1
    pages: int = 1


class AdStatsResponse(BaseModel):
    """Response schema for ads statistics."""

    total: int
    active: int
    pending_review: int
    platform_ads: int
    user_ads: int


class ImageUploadResponse(BaseModel):
    """Response schema for image upload."""

    url: str = Field(..., description="Relative URL to uploaded image")
    filename: str = Field(..., description="Stored filename (UUID-based)")
    size_bytes: int = Field(..., description="File size in bytes")
