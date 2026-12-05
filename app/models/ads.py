"""Ads models — platform ads (admin) and user-created ads."""

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

from app.models.base import BaseModel


class Ad(BaseModel):
    """
    Unified ad model.

    ad_type = 'platform'  → admin creates to promote Vrenum services
    ad_type = 'user'      → user creates personal/profile ad
    """

    __tablename__ = "ads"

    # Ownership
    created_by = Column(String, nullable=False, index=True)  # user_id (admin or user)
    ad_type = Column(String(20), nullable=False, index=True)  # 'platform' | 'user'

    # Content
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=True)  # profile pic / banner
    cta_text = Column(String(100), nullable=True)  # e.g. "Get Started"
    cta_url = Column(String(500), nullable=True)  # destination link

    # Targeting / placement
    platforms = Column(String(500), nullable=True)  # comma-sep: facebook,instagram,x
    target_audience = Column(Text, nullable=True)  # free-text description / JSON tags

    # Lifecycle
    status = Column(String(20), default="draft", server_default="draft", nullable=False, index=True)
    # draft | active | paused | rejected | archived
    published_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

    # Admin review (for user ads)
    reviewed_by = Column(String, nullable=True)
    review_note = Column(String(500), nullable=True)

    # Metrics (lightweight counters; heavy analytics go to a separate table)
    impressions = Column(Integer, default=0, server_default="0", nullable=False)
    clicks = Column(Integer, default=0, server_default="0", nullable=False)

    # User-ad extras
    profile_name = Column(String(150), nullable=True)  # display name on the ad
    is_public = Column(Boolean, default=True, server_default="true", nullable=False)  # show in public feed

    def __repr__(self) -> str:
        return f"<Ad id={self.id} type={self.ad_type} status={self.status}>"
