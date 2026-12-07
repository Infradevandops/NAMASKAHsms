"""Tests for ad image upload endpoints."""

import io


class TestAdImageUpload:
    """Test ad image upload endpoints."""

    def test_upload_image_success_jpeg(self, authenticated_client):
        """User can upload JPEG image."""
        image_data = b"\xFF\xD8\xFF\xE0" + b"\x00" * 100  # Minimal JPEG

        response = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["url"].startswith("/uploads/ads/")
        assert data["url"].endswith(".jpg")
        assert data["size_bytes"] == len(image_data)

    def test_upload_image_success_png(self, authenticated_client):
        """User can upload PNG image."""
        image_data = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100  # Minimal PNG

        response = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("test.png", io.BytesIO(image_data), "image/png")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["url"].endswith(".png")

    def test_upload_image_success_webp(self, authenticated_client):
        """User can upload WebP image."""
        image_data = b"RIFF" + b"\x00" * 100  # Minimal WebP

        response = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("test.webp", io.BytesIO(image_data), "image/webp")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["url"].endswith(".webp")

    def test_upload_image_rejects_pdf(self, authenticated_client):
        """Upload rejects PDF files."""
        pdf_data = b"%PDF-1.4" + b"\x00" * 100

        response = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("test.pdf", io.BytesIO(pdf_data), "application/pdf")},
        )
        assert response.status_code == 400
        assert "not allowed" in response.json()["message"]

    def test_upload_image_rejects_oversized(self, authenticated_client):
        """Upload rejects files larger than 5 MB."""
        # Create 6 MB file
        large_data = b"\x00" * (6 * 1024 * 1024)

        response = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("large.jpg", io.BytesIO(large_data), "image/jpeg")},
        )
        assert response.status_code == 400
        assert "too large" in response.json()["message"]

    def test_upload_image_requires_auth(self, client):
        """Upload requires authentication."""
        image_data = b"\xFF\xD8\xFF\xE0" + b"\x00" * 100

        response = client.post(
            "/api/ads/upload-image",
            files={"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")},
        )
        assert response.status_code == 401

    def test_admin_upload_image_success(self, authenticated_admin_client):
        """Admin can upload image."""
        image_data = b"\xFF\xD8\xFF\xE0" + b"\x00" * 100

        response = authenticated_admin_client.post(
            "/api/ads/admin/upload-image",
            files={"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["url"].startswith("/uploads/ads/")

    def test_admin_upload_requires_admin(self, authenticated_client):
        """Admin upload requires admin role."""
        image_data = b"\xFF\xD8\xFF\xE0" + b"\x00" * 100

        response = authenticated_client.post(
            "/api/ads/admin/upload-image",
            files={"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")},
        )
        assert response.status_code == 403

    def test_upload_returns_correct_size(self, authenticated_client):
        """Upload response includes correct file size."""
        image_data = b"\xFF\xD8\xFF\xE0" + b"\x00" * 1000

        response = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["size_bytes"] == len(image_data)

    def test_upload_generates_unique_filenames(self, authenticated_client):
        """Multiple uploads generate unique filenames."""
        image_data = b"\xFF\xD8\xFF\xE0" + b"\x00" * 100

        response1 = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")},
        )
        response2 = authenticated_client.post(
            "/api/ads/upload-image",
            files={"file": ("test.jpg", io.BytesIO(image_data), "image/jpeg")},
        )

        assert response1.status_code == 200
        assert response2.status_code == 200

        url1 = response1.json()["url"]
        url2 = response2.json()["url"]
        assert url1 != url2  # Different filenames
