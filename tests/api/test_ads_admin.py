"""API tests for admin ads endpoints."""

from datetime import datetime, timezone

from app.models.ads import Ad


class TestAdminAdsEndpoints:
    """Test admin ads endpoints."""

    def test_create_platform_ad_success(self, authenticated_admin_client, admin_user):
        """Admin can create a platform ad."""
        response = authenticated_admin_client.post(
            "/api/admin/ads",
            json={
                "title": "New Platform Ad",
                "body": "Platform ad body",
                "cta_text": "Get Started",
                "cta_url": "https://vrenum.app",
                "platforms": "facebook,instagram",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "New Platform Ad"
        assert data["ad_type"] == "platform"
        assert data["status"] == "draft"
        assert data["created_by"] == admin_user.id

    def test_create_ad_requires_admin(self, authenticated_client):
        """Non-admin cannot create ads."""
        response = authenticated_client.post(
            "/api/admin/ads",
            json={
                "title": "Test Ad",
                "body": "Test body",
            },
        )
        assert response.status_code == 403

    def test_list_ads_filter_by_type(self, authenticated_admin_client, db, admin_user):
        """Admin can list ads filtered by type."""
        # Create platform ad
        ad1 = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Platform Ad",
            body="Platform body",
        )
        db.add(ad1)
        db.commit()

        response = authenticated_admin_client.get("/api/admin/ads?ad_type=platform")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert all(item["ad_type"] == "platform" for item in data["items"])

    def test_list_ads_filter_by_status(self, authenticated_admin_client, db, admin_user):
        """Admin can list ads filtered by status."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Draft Ad",
            body="Draft body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.get("/api/admin/ads?status=draft")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert all(item["status"] == "draft" for item in data["items"])

    def test_publish_ad_sets_active(self, authenticated_admin_client, db, admin_user):
        """Publishing an ad sets status to active."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.post(f"/api/admin/ads/{ad.id}/publish")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "active"

        # Verify in DB
        db.refresh(ad)
        assert ad.status == "active"

    def test_publish_ad_sets_published_at(self, authenticated_admin_client, db, admin_user):
        """Publishing an ad sets published_at timestamp."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        before = datetime.now(timezone.utc).replace(tzinfo=None)
        authenticated_admin_client.post(f"/api/admin/ads/{ad.id}/publish")
        after = datetime.now(timezone.utc).replace(tzinfo=None)

        db.refresh(ad)
        assert ad.published_at is not None
        assert before <= ad.published_at <= after

    def test_pause_ad(self, authenticated_admin_client, db, admin_user):
        """Admin can pause an active ad."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="active",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.post(f"/api/admin/ads/{ad.id}/pause")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "paused"

    def test_reject_ad_requires_note(self, authenticated_admin_client, db, admin_user):
        """Rejecting an ad requires a note."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="user",
            title="User Ad",
            body="User body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.post(
            f"/api/admin/ads/{ad.id}/reject",
            json={"note": ""},
        )
        assert response.status_code == 422  # Validation error

    def test_reject_ad_sets_review_note(self, authenticated_admin_client, db, admin_user):
        """Rejecting an ad sets the review note."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="user",
            title="User Ad",
            body="User body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.post(
            f"/api/admin/ads/{ad.id}/reject",
            json={"note": "Inappropriate content"},
        )
        assert response.status_code == 200

        db.refresh(ad)
        assert ad.status == "rejected"
        assert ad.review_note == "Inappropriate content"

    def test_archive_ad(self, authenticated_admin_client, db, admin_user):
        """Admin can archive an ad."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="active",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.delete(f"/api/admin/ads/{ad.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "archived"

    def test_update_ad_title(self, authenticated_admin_client, db, admin_user):
        """Admin can update ad title."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Old Title",
            body="Test body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.patch(
            f"/api/admin/ads/{ad.id}",
            json={"title": "New Title"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "New Title"

    def test_update_ad_platforms(self, authenticated_admin_client, db, admin_user):
        """Admin can update ad platforms."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            platforms="facebook",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.patch(
            f"/api/admin/ads/{ad.id}",
            json={"platforms": "facebook,instagram,x"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["platforms"] == "facebook,instagram,x"

    def test_stats_summary_counts(self, authenticated_admin_client, db, admin_user):
        """Stats endpoint returns correct counts."""
        # Create test ads
        for i in range(3):
            ad = Ad(
                created_by=admin_user.id,
                ad_type="platform",
                title=f"Ad {i}",
                body="Body",
                status="active",
            )
            db.add(ad)
        db.commit()

        response = authenticated_admin_client.get("/api/admin/ads/stats/summary")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 3
        assert data["active"] >= 3
        assert data["platform_ads"] >= 3

    def test_stats_summary_pending_review(self, authenticated_admin_client, db, admin_user, test_user):
        """Stats endpoint counts pending user ads."""
        ad = Ad(
            created_by=test_user.id,
            ad_type="user",
            title="User Ad",
            body="Body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.get("/api/admin/ads/stats/summary")
        assert response.status_code == 200
        data = response.json()
        assert data["pending_review"] >= 1

    def test_unauthenticated_create_returns_401(self, client):
        """Unauthenticated request returns 401."""
        response = client.post(
            "/api/admin/ads",
            json={"title": "Test", "body": "Body"},
        )
        assert response.status_code == 401

    def test_non_admin_create_returns_403(self, authenticated_client):
        """Non-admin user returns 403."""
        response = authenticated_client.post(
            "/api/admin/ads",
            json={"title": "Test", "body": "Body"},
        )
        assert response.status_code == 403

    def test_publish_nonexistent_ad_returns_404(self, authenticated_admin_client):
        """Publishing nonexistent ad returns 404."""
        response = authenticated_admin_client.post("/api/admin/ads/nonexistent/publish")
        assert response.status_code == 404

    def test_reject_nonexistent_ad_returns_404(self, authenticated_admin_client):
        """Rejecting nonexistent ad returns 404."""
        response = authenticated_admin_client.post(
            "/api/admin/ads/nonexistent/reject",
            json={"note": "Test"},
        )
        assert response.status_code == 404

    def test_list_pagination(self, authenticated_admin_client, db, admin_user):
        """List endpoint supports pagination."""
        # Create multiple ads
        for i in range(5):
            ad = Ad(
                created_by=admin_user.id,
                ad_type="platform",
                title=f"Ad {i}",
                body="Body",
            )
            db.add(ad)
        db.commit()

        response = authenticated_admin_client.get("/api/admin/ads?page=1&size=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 2
        assert data["page"] == 1

    def test_list_returns_correct_total(self, authenticated_admin_client, db, admin_user):
        """List endpoint returns correct total count."""
        initial_count = authenticated_admin_client.get("/api/admin/ads").json()["total"]

        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="New Ad",
            body="Body",
        )
        db.add(ad)
        db.commit()

        response = authenticated_admin_client.get("/api/admin/ads")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == initial_count + 1
