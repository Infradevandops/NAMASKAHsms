"""Tests for billing endpoints."""


class TestBilling:

    def test_get_pricing_services(self, client):

        response = client.get("/api/services/stock")
        assert response.status_code == 200
        data = response.json()
        assert "services" in data

    def test_get_balance(self, client, regular_user, user_token):

        token = user_token(regular_user.id, regular_user.email)
        response = client.get("/api/wallet/balance", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert "credits" in data

    def test_add_credits_admin(self, client, admin_user, admin_token):

        token = admin_token(admin_user.id, admin_user.email)
        response = client.post(
            "/api/admin/users/{}/credits".format(admin_user.id),
            json={"amount": 50.0, "description": "Test credit"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code in (200, 201)

    def test_add_credits_non_admin_fails(self, client, regular_user, user_token):

        token = user_token(regular_user.id, regular_user.email)
        response = client.post(
            "/api/admin/users/{}/credits".format(regular_user.id),
            json={"amount": 10.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code in (401, 403)
