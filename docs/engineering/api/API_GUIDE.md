# Vrenum SMS API Guide

**Version**: 4.9.0
**Last Updated**: November 28, 2026
**Status**: Current Implementation

---

## API Versions

### Current Version (v1)
- **Base URL**: `/api/v1` and `/api`
- **Status**: Stable
- **Documentation**: Use this guide for all new integrations.
- **Note**: Both `/api/v1` and `/api` prefixes are supported for backward compatibility.

---

## Authentication

### JWT Token
All protected endpoints require a JWT token in the `Authorization` header:

```
Authorization: Bearer <token>
```

### Token Expiry
- Access tokens expire after 15 minutes
- Refresh tokens expire after 7 days
- Idle timeout: 1 hour (session invalidation)
- Tokens stored in HttpOnly cookies (secure)

---

## Response Format

### Success Response
```json
{
  "success": true,
  "message": "Operation successful",
  "data": {}
}
```

### Error Response
```json
{
  "success": false,
  "error": "Error message",
  "detail": "Detailed error information",
  "status_code": 400
}
```

---

## Endpoints

### Authentication

#### Register User
- **POST** `/api/v1/auth/register`
- **Body**: `{"email": "user@example.com", "password": "<your-password>"}`
- **Response**: User object with access token

#### Login
- **POST** `/api/v1/auth/login`
- **Body**: `{"email": "user@example.com", "password": "<your-password>"}`
- **Response**: User object with access token

### Verification

#### Create Verification
- **POST** `/api/verify/create` or `/api/v1/verify/create`
- **Body**:
  ```json
  {
    "service": "telegram",
    "country": "US",
    "area_codes": ["212"],
    "carriers": ["Verizon"],
    "idempotency_key": "550e8400-e29b-41d4-a716-446655440000"
  }
  ```
- **Response**: Verification object including `assigned_area_code`, `assigned_carrier`, `fallback_applied`, and `same_state_fallback`.
- **Note**: Area code matching is best-effort (fallback occurs if unavailable). Carrier matching is **STRICT** (fails with 409 if unavailable).

#### Get Verification Status
- **GET** `/api/v1/verify/{verification_id}`
- **Response**: Verification object

#### Get Verification History
- **GET** `/api/v1/verify/history`
- **Auth**: Required
- **Response**: List of verifications

#### Cancel Verification
- **DELETE** `/api/v1/verify/{verification_id}`
- **Auth**: Required
- **Response**: Success message

### Billing

#### Add Credits
- **POST** `/api/wallet/paystack/initialize`
- **Auth**: Required
- **Body**: `{"amount": 50}`
- **Response**: Paystack authorization URL

#### Verify Payment
- **POST** `/api/wallet/paystack/verify`
- **Auth**: Required
- **Body**: `{"reference": "paystack_reference"}`
- **Response**: Transaction object

#### Get Balance
- **GET** `/api/wallet/balance`
- **Auth**: Required
- **Response**: Balance object with current credits

#### Transaction History
- **GET** `/api/wallet/transactions`
- **Auth**: Required
- **Response**: List of transactions

### System

#### Health Check
- **GET** `/api/system/health` or `/health`
- **Response**: Health status

#### Get Countries
- **GET** `/api/countries`
- **Response**: List of countries with services

#### Get Services
- **GET** `/api/services`
- **Query**: `?country=US`
- **Response**: List of available services with pricing

#### Get User Profile
- **GET** `/api/user/profile`
- **Auth**: Required
- **Response**: User object with tier and preferences

#### Update User Settings
- **POST** `/api/user/settings`
- **Auth**: Required
- **Body**: User preferences
- **Response**: Updated user object

---

## Error Codes

| Code | Message | Description |
|------|---------|-------------|
| 400 | Bad Request | Invalid request parameters |
| 401 | Unauthorized | Missing or invalid authentication |
| 402 | Payment Required | Insufficient credits |
| 403 | Forbidden | CSRF token invalid |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Requested carrier unavailable (Strict enforcement) |
| 422 | Validation Error | Invalid input data |
| 500 | Internal Server Error | Server error |
| 503 | Service Unavailable | SMS provider temporarily down |

---

## Rate Limiting

- **Limit**: 100 requests per hour
- **Header**: `X-RateLimit-Remaining`

---

## CSRF Protection

All state-changing requests (POST, PUT, DELETE) require a CSRF token:

```
X-CSRF-Token: <token>
```

Token is provided in response headers and cookies.

---

## Examples

### Register and Get Token
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "<your-password>"}'
```

### Create Verification
```bash
curl -X POST http://localhost:8000/verify/create \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"service_name": "telegram", "country": "US"}'
```

### Add Credits
```bash
curl -X POST http://localhost:8000/api/billing/add-credits \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"amount": 50}'
```

---

## Best Practices

1. **Store tokens securely** - Use httpOnly cookies or secure storage
2. **Refresh tokens** - Refresh before expiry
3. **Handle errors** - Check error responses and retry appropriately
4. **Rate limiting** - Implement exponential backoff
5. **CSRF protection** - Always include CSRF token for state-changing requests

---

## Support

For issues or questions, contact support@namaskah.app

## Tier-Gated Endpoints

### Requires: payg+
- GET /api/keys
- POST /api/keys/generate
- GET /api/affiliate/stats

### Requires: pro+
- POST /api/verify/bulk
- GET /api/analytics/advanced


## Tier Requirements

All endpoints return 402 if tier insufficient:
```json
{
  "message": "This feature requires Pro tier or higher",
  "current_tier": "freemium",
  "required_tier": "pro",
  "upgrade_url": "/billing/upgrade",
  "timestamp": "2025-01-02T10:00:00Z"
}
```
