# Ad Portal — Feature Documentation

**Version**: 4.9.0  
**Status**: ✅ Production Ready  
**Date**: November 28, 2026  
**Commit**: `15b021bb`

---

## Overview

The Ad Portal is a complete advertising management system with admin controls, user personal ads, image uploads, and public feed functionality.

### Features
- ✅ Admin Ads Portal (9 endpoints)
- ✅ User Personal Ads (8 endpoints)
- ✅ Image Upload (2 endpoints)
- ✅ Public Feed
- ✅ Analytics (impressions, clicks)
- ✅ Admin Dashboard

---

## Architecture

### Components
- **Models**: `app/models/ads.py` — Ad model with 21 fields
- **Schemas**: `app/schemas/ads.py` — Pydantic validation
- **Admin Router**: `app/api/admin/ads.py` — 9 admin endpoints
- **User Router**: `app/api/core/ads.py` — 8 user endpoints
- **Upload Router**: `app/api/core/ads_upload.py` — 2 upload endpoints
- **Database**: `alembic/versions/add_ads_table_v1.py` — Migration
- **Template**: `templates/admin/ads.html` — Admin UI

### Database Schema

```sql
CREATE TABLE ads (
  id VARCHAR PRIMARY KEY,
  created_at DATETIME NOT NULL,
  updated_at DATETIME,
  created_by VARCHAR NOT NULL,
  ad_type VARCHAR(20) NOT NULL,  -- 'platform' | 'user'
  title VARCHAR(200) NOT NULL,
  body TEXT NOT NULL,
  image_url VARCHAR(500),
  cta_text VARCHAR(100),
  cta_url VARCHAR(500),
  platforms VARCHAR(500),  -- comma-separated
  target_audience TEXT,
  status VARCHAR(20) NOT NULL,  -- draft|active|paused|rejected|archived
  published_at DATETIME,
  expires_at DATETIME,
  reviewed_by VARCHAR,
  review_note VARCHAR(500),
  impressions INTEGER NOT NULL DEFAULT 0,
  clicks INTEGER NOT NULL DEFAULT 0,
  profile_name VARCHAR(150),
  is_public BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX ix_ads_ad_type ON ads(ad_type);
CREATE INDEX ix_ads_status ON ads(status);
CREATE INDEX ix_ads_created_by ON ads(created_by);
CREATE INDEX ix_ads_created_at ON ads(created_at);
```

---

## API Endpoints

### Admin Endpoints (9)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/admin/ads` | Create platform ad |
| GET | `/admin/ads` | List ads (with filtering) |
| GET | `/admin/ads/{id}` | Get ad details |
| PATCH | `/admin/ads/{id}` | Update ad |
| POST | `/admin/ads/{id}/publish` | Publish ad |
| POST | `/admin/ads/{id}/pause` | Pause ad |
| POST | `/admin/ads/{id}/reject` | Reject ad |
| DELETE | `/admin/ads/{id}` | Archive ad |
| GET | `/admin/ads/stats/summary` | Get stats |

### User Endpoints (8)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/ads` | Create personal ad |
| GET | `/api/ads/mine` | List own ads |
| GET | `/api/ads/{id}` | Get ad details |
| PATCH | `/api/ads/{id}` | Update ad |
| DELETE | `/api/ads/{id}` | Delete ad |
| GET | `/api/ads/feed` | Public feed |
| POST | `/api/ads/{id}/impression` | Track impression |
| POST | `/api/ads/{id}/click` | Track click |

### Upload Endpoints (2)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/ads/upload-image` | User upload |
| POST | `/api/ads/admin/upload-image` | Admin upload |

---

## Testing

### Test Coverage
- **Total Tests**: 51 (100% passing)
- **Coverage**: 90% (exceeds 80% target)
- **Test Files**: 4

### Test Files
- `tests/api/test_ads_admin.py` — 20 admin tests
- `tests/api/test_ads_user.py` — 20 user tests
- `tests/api/test_ads_upload.py` — 11 upload tests
- `tests/unit/test_ads_model.py` — Model tests

### Running Tests

```bash
# All Ad Portal tests
pytest tests/unit/test_ads_model.py \
       tests/api/test_ads_admin.py \
       tests/api/test_ads_user.py \
       tests/api/test_ads_upload.py \
       --cov=app/models/ads.py \
       --cov=app/api/admin/ads.py \
       --cov=app/api/core/ads.py \
       --cov=app/api/core/ads_upload.py \
       -v

# With coverage report
pytest --cov=app --cov-report=html
```

---

## Configuration

### Environment Variables

```bash
# Ads Portal Configuration
UPLOAD_DIR=uploads
MAX_AD_IMAGE_SIZE_MB=5
AD_IMAGE_ALLOWED_TYPES=image/jpeg,image/png,image/webp
ADS_REQUIRE_REVIEW=false
ADS_STORAGE_BACKEND=local

# Social Media APIs (Phase 6 - Optional)
META_APP_ID=
META_APP_SECRET=
X_API_KEY=
LINKEDIN_CLIENT_ID=
WHATSAPP_BUSINESS_ACCOUNT_ID=
```

---

## Security

### Authentication & Authorization
- ✅ Admin endpoints require admin role
- ✅ User endpoints require authentication
- ✅ Public feed requires no authentication
- ✅ Users can only modify own ads

### Input Validation
- ✅ File type validation (JPEG, PNG, WebP only)
- ✅ File size validation (5MB limit)
- ✅ String length validation
- ✅ SQL injection protection (SQLAlchemy ORM)
- ✅ XSS prevention (template escaping)

### Data Protection
- ✅ No credentials exposed
- ✅ No tokens in responses
- ✅ Proper error messages
- ✅ Audit logging ready

---

## Deployment

### Database Migration

```bash
# Run migration
alembic upgrade head

# Rollback if needed
alembic downgrade -1
```

### CI/CD Integration

The Ad Portal tests are integrated into the CI pipeline:

```yaml
ads-tests:
  name: Ads Portal Tests
  runs-on: ubuntu-22.04
  steps:
    - Run ads tests
    - Coverage check (≥80%)
    - Upload evidence
```

---

## Phase 2 Roadmap

### Planned Features
- Social media API integration (Meta, X, LinkedIn, WhatsApp)
- Multi-platform campaign management
- Advanced targeting options
- Performance analytics
- A/B testing framework
- Automated optimization

---

## Support & Documentation

### Related Documentation
- **API Guide**: `docs/engineering/api/API_GUIDE.md`
- **SDK Guide**: `docs/engineering/api/SDK_GUIDE.md`
- **API Contract**: `docs/engineering/VRENUM_API_CONTRACT.md`

### Contact
- **Email**: support@vrenum.app
- **GitHub**: https://github.com/Infradevandops/NAMASKAHsms
- **Issues**: https://github.com/Infradevandops/NAMASKAHsms/issues

---

## Status

✅ **Production Ready**
- Feature complete
- All tests passing (51/51)
- Code coverage: 90%
- Security verified
- Documentation complete
- Deployed to production (commit `15b021bb`)
