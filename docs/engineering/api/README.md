# API Documentation

**Version**: 4.9.0  
**Last Updated**: November 28, 2026  
**Status**: Current Implementation

---

## Quick Links

- **[API Guide](./API_GUIDE.md)** — REST API endpoints and authentication
- **[SDK Guide](./SDK_GUIDE.md)** — Python and JavaScript SDK documentation
- **[Tier Management](./TIER_MANAGEMENT_API.md)** — Subscription tier API
- **[API Contract](../VRENUM_API_CONTRACT.md)** — Design intent and public API contract

---

## Overview

Vrenum provides a comprehensive REST API and SDKs for SMS verification, voice verification, and number rentals across multiple providers.

### Key Features
- Multi-provider abstraction (TextVerified, 5sim, Telnyx, PVAPins)
- Automatic polling and retry logic
- Idempotency support
- Webhook integration
- Type-safe SDKs (Python, JavaScript/TypeScript)

---

## Getting Started

### 1. Get API Key
1. Log in to https://vrenum.app
2. Go to **Settings → API Keys**
3. Click **Generate New Key**

### 2. Install SDK

**Python**:
```bash
pip install vrenum
```

**JavaScript**:
```bash
npm install @vrenum/sdk
```

### 3. Create Verification

**Python**:
```python
import vrenum

client = vrenum.Client(api_key="vr_...")
session = await client.verify("telegram", country="US")
print(session.sms_code)
```

**JavaScript**:
```javascript
import { VrenumClient } from '@vrenum/sdk';

const client = new VrenumClient({ apiKey: 'vr_...' });
const session = await client.verify('telegram', { country: 'US' });
console.log(session.smsCode);
```

---

## API Versions

### Current Version (v1)
- **Base URL**: `/api/v1` and `/api`
- **Status**: Stable
- **Both prefixes supported** for backward compatibility

---

## Authentication

All protected endpoints require JWT token:

```
Authorization: Bearer <token>
```

### Token Details
- **Access Token TTL**: 15 minutes
- **Refresh Token TTL**: 7 days
- **Idle Timeout**: 1 hour
- **Storage**: HttpOnly cookies

---

## Rate Limiting

- **Limit**: 100 requests per hour
- **Header**: `X-RateLimit-Remaining`

---

## Error Handling

### Common Error Codes

| Code | Message | Description |
|------|---------|-------------|
| 400 | Bad Request | Invalid parameters |
| 401 | Unauthorized | Missing/invalid auth |
| 402 | Payment Required | Insufficient credits |
| 403 | Forbidden | Access denied |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Carrier unavailable |
| 422 | Validation Error | Invalid input |
| 500 | Server Error | Internal error |
| 503 | Service Unavailable | Provider down |

---

## Documentation Files

### API_GUIDE.md
Complete REST API reference with all endpoints, request/response formats, and examples.

**Covers**:
- Authentication
- Verification endpoints
- Billing endpoints
- System endpoints
- Error codes
- Rate limiting
- CSRF protection

### SDK_GUIDE.md
Comprehensive SDK documentation for Python and JavaScript with code examples.

**Covers**:
- Installation
- Authentication
- Verification
- Rentals
- Account management
- Error handling
- Retry policy
- Idempotency
- Webhooks
- Best practices

### TIER_MANAGEMENT_API.md
Subscription tier management and API key administration.

**Covers**:
- Tier types and pricing
- API endpoints
- API key management
- Feature access
- Security

### VRENUM_API_CONTRACT.md
Design intent document defining the public API contract and abstraction layer.

**Covers**:
- Design principles
- Public objects
- Hidden fields
- API endpoints
- SDK surface
- Retry policy
- Webhook payload
- Versioning

---

## Support

- **Documentation**: https://vrenum.app/docs
- **Email**: support@vrenum.app
- **GitHub**: https://github.com/Infradevandops/NAMASKAHsms
- **Issues**: https://github.com/Infradevandops/NAMASKAHsms/issues

---

## Changelog

### v4.9.0 (November 28, 2026)
- ✅ Updated API documentation
- ✅ Created comprehensive SDK guide
- ✅ Updated tier management API
- ✅ Consolidated API documentation
- ✅ Added code examples (Python & JavaScript)
