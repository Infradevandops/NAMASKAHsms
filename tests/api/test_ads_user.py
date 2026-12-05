"""API tests for user-facing ads endpoints."""

from app.models.ads import Ad


class TestUserAdsEndpoints:
    """Test user-facing ads endpoints."""

    def test_feed_returns_only_active_ads(self, client, db, admin_user):
        """Feed returns only active ads."""
        # Create active ad
        active = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Active Ad",
            body="Active body",
            status="active",
            is_public=True,
        )
        db.add(active)
        db.commit()

        response = client.get("/api/ads/feed")
        assert response.status_code == 200
        data = response.json()
        assert all(item["status"] == "active" for item in data["items"])

    def test_feed_excludes_draft_ads(self, client, db, admin_user):
        """Feed excludes draft ads."""
        draft = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Draft Ad",
            body="Draft body",
            status="draft",
        )
        db.add(draft)
        db.commit()

        response = client.get("/api/ads/feed")
        assert response.status_code == 200
        data = response.json()
        assert all(item["id"] != draft.id for item in data["items"])

    def test_feed_excludes_private_ads(self, client, db, admin_user):
        """Feed excludes private ads."""
        private = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Private Ad",
            body="Private body",
            status="active",
            is_public=False,
        )
        db.add(private)
        db.commit()

        response = client.get("/api/ads/feed")
        assert response.status_code == 200
        data = response.json()
        assert all(item["id"] != private.id for item in data["items"])

    def test_feed_no_auth_required(self, client):
        """Feed endpoint requires no authentication."""
        response = client.get("/api/ads/feed")
        assert response.status_code == 200

    def test_create_user_ad_success(self, authenticated_client, test_user):
        """User can create a personal ad."""
        response = authenticated_client.post(
            "/api/ads",
            json={
                "title": "My Ad",
                "body": "My ad body",
                "profile_name": "My Profile",
                "cta_text": "Learn More",
                "cta_url": "https://example.com",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "My Ad"
        assert data["ad_type"] == "user"
        assert data["status"] == "draft"
        assert data["created_by"] == test_user.id

    def test_create_user_ad_status_is_draft(self, authenticated_client):
        """User ad creation sets status to draft."""
        response = authenticated_client.post(
            "/api/ads",
            json={
                "title": "Test Ad",
                "body": "Test body",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "draft"

    def test_create_user_ad_requires_auth(self, client):
        """Creating user ad requires authentication."""
        response = client.post(
            "/api/ads",
            json={
                "title": "Test Ad",
                "body": "Test body",
            },
        )
        assert response.status_code == 401

    def test_my_ads_returns_only_own(self, authenticated_client, test_user, db, admin_user):
        """My ads endpoint returns only user's own ads."""
        # Create ad for another user
        other_ad = Ad(
            created_by=admin_user.id,
            ad_type="user",
            title="Other Ad",
            body="Other body",
        )
        db.add(other_ad)
        db.commit()

        response = authenticated_client.get("/api/ads/mine")
        assert response.status_code == 200
        data = response.json()
        assert all(item["created_by"] == test_user.id for item in data["items"])

    def test_my_ads_excludes_other_users(self, authenticated_client, test_user, db, admin_user):
        """My ads excludes other users' ads."""
        other_ad = Ad(
            created_by=admin_user.id,
            ad_type="user",
            title="Other Ad",
            body="Other body",
        )
        db.add(other_ad)
        db.commit()

        response = authenticated_client.get("/api/ads/mine")
        assert response.status_code == 200
        data = response.json()
        assert all(item["id"] != other_ad.id for item in data["items"])

    def test_update_own_ad_success(self, authenticated_client, test_user, db):
        """User can update own ad."""
        ad = Ad(
            created_by=test_user.id,
            ad_type="user",
            title="Original Title",
            body="Original body",
            status="draft",
        )
        db.add(ad)
        db.commit()

        response = authenticated_client.patch(
            f"/api/ads/{ad.id}",
            json={"title": "Updated Title"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"

    def test_update_own_ad_requeues_for_review(self, authenticated_client, test_user, db):
        """Updating rejected ad requeues for review."""
        ad = Ad(
            created_by=test_user.id,
            ad_type="user",
            title="Test Ad",
            body="Test body",
            status="rejected",
        )
        db.add(ad)
        db.commit()

        response = authenticated_client.patch(
            f"/api/ads/{ad.id}",
            json={"body": "Updated body"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "draft"

    def test_update_active_ad_blocked(self, authenticated_client, test_user, db):
        """User cannot update active ad."""
        ad = Ad(
            created_by=test_user.id,
            ad_type="user",
            title="Active Ad",
            body="Active body",
            status="active",
        )
        db.add(ad)
        db.commit()

        response = authenticated_client.patch(
            f"/api/ads/{ad.id}",
            json={"title": "New Title"},
        )
        assert response.status_code == 400

    def test_update_other_users_ad_returns_404(self, authenticated_client, admin_user, db):
        """User cannot update other user's ad."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="user",
            title="Other Ad",
            body="Other body",
        )
        db.add(ad)
        db.commit()

        response = authenticated_client.patch(
            f"/api/ads/{ad.id}",
            json={"title": "Hacked"},
        )
        assert response.status_code == 404

    def test_delete_own_ad_archives(self, authenticated_client, test_user, db):
        """User can delete own ad (archives it)."""
        ad = Ad(
            created_by=test_user.id,
            ad_type="user",
            title="Test Ad",
            body="Test body",
        )
        db.add(ad)
        db.commit()

        response = authenticated_client.delete(f"/api/ads/{ad.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "archived"

    def test_delete_other_users_ad_returns_404(self, authenticated_client, admin_user, db):
        """User cannot delete other user's ad."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="user",
            title="Other Ad",
            body="Other body",
        )
        db.add(ad)
        db.commit()

        response = authenticated_client.delete(f"/api/ads/{ad.id}")
        assert response.status_code == 404

    def test_impression_increments_counter(self, client, db, admin_user):
        """Recording impression increments counter."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="active",
            impressions=0,
        )
        db.add(ad)
        db.commit()

        response = client.post(f"/api/ads/{ad.id}/impression")
        assert response.status_code == 200

        db.refresh(ad)
        assert ad.impressions == 1

    def test_click_increments_counter(self, client, db, admin_user):
        """Recording click increments counter."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="active",
            clicks=0,
        )
        db.add(ad)
        db.commit()

        response = client.post(f"/api/ads/{ad.id}/click")
        assert response.status_code == 200

        db.refresh(ad)
        assert ad.clicks == 1

    def test_impression_on_inactive_ad_noop(self, client, db, admin_user):
        """Recording impression on inactive ad does nothing."""
        ad = Ad(
            created_by=admin_user.id,
            ad_type="platform",
            title="Test Ad",
            body="Test body",
            status="draft",
            impressions=0,
        )
        db.add(ad)
        db.commit()

        response = client.post(f"/api/ads/{ad.id}/impression")
        assert response.status_code == 200

        db.refresh(ad)
        assert ad.impressions == 0  # Not incremented
