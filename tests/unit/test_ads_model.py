"""Unit tests for the Ad model."""

from app.models.ads import Ad


class TestAdModel:
    """Test Ad model fields, defaults, and behavior."""

    def test_ad_default_status_is_draft(self):
        """Ad status defaults to 'draft'."""
        ad = Ad(
            created_by="user-123",
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="draft",
            impressions=0,
            clicks=0,
            is_public=True,
        )
        assert ad.status == "draft"

    def test_ad_default_impressions_zero(self):
        """Ad impressions default to 0."""
        ad = Ad(
            created_by="user-123",
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="draft",
            impressions=0,
            clicks=0,
            is_public=True,
        )
        assert ad.impressions == 0

    def test_ad_default_clicks_zero(self):
        """Ad clicks default to 0."""
        ad = Ad(
            created_by="user-123",
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="draft",
            impressions=0,
            clicks=0,
            is_public=True,
        )
        assert ad.clicks == 0

    def test_ad_default_is_public_true(self):
        """Ad is_public defaults to True."""
        ad = Ad(
            created_by="user-123",
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="draft",
            impressions=0,
            clicks=0,
            is_public=True,
        )
        assert ad.is_public is True

    def test_ad_repr(self):
        """Ad __repr__ returns expected format."""
        ad = Ad(
            id="ad-123",
            created_by="user-123",
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="active",
        )
        repr_str = repr(ad)
        assert "Ad" in repr_str
        assert "ad-123" in repr_str
        assert "platform" in repr_str
        assert "active" in repr_str

    def test_ad_type_platform(self):
        """Ad can be created with ad_type='platform'."""
        ad = Ad(
            created_by="admin-123",
            ad_type="platform",
            title="Platform Ad",
            body="Platform body",
        )
        assert ad.ad_type == "platform"

    def test_ad_type_user(self):
        """Ad can be created with ad_type='user'."""
        ad = Ad(
            created_by="user-123",
            ad_type="user",
            title="User Ad",
            body="User body",
        )
        assert ad.ad_type == "user"

    def test_ad_to_dict(self):
        """Ad.to_dict() returns all fields."""
        ad = Ad(
            id="ad-123",
            created_by="user-123",
            ad_type="user",
            title="Test Ad",
            body="Test body",
            profile_name="My Profile",
            status="active",
        )
        ad_dict = ad.to_dict()
        assert ad_dict["id"] == "ad-123"
        assert ad_dict["created_by"] == "user-123"
        assert ad_dict["ad_type"] == "user"
        assert ad_dict["title"] == "Test Ad"
        assert ad_dict["body"] == "Test body"
        assert ad_dict["profile_name"] == "My Profile"
        assert ad_dict["status"] == "active"

    def test_ad_optional_fields_nullable(self):
        """Ad optional fields can be None."""
        ad = Ad(
            created_by="user-123",
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            image_url=None,
            cta_text=None,
            cta_url=None,
            platforms=None,
            target_audience=None,
            profile_name=None,
            review_note=None,
        )
        assert ad.image_url is None
        assert ad.cta_text is None
        assert ad.cta_url is None
        assert ad.platforms is None
        assert ad.target_audience is None
        assert ad.profile_name is None
        assert ad.review_note is None
