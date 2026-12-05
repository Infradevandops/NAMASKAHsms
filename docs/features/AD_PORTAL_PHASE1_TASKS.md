# PHASE 1: AD PORTAL MVP - IMPLEMENTATION TASKS

**Duration**: 4 weeks
**Goal**: Functional Google Ads integration with demographic/geographic targeting
**Budget**: $0 (sandbox only)

---

## WEEK 1: DATABASE & MODELS

### Task 1.1: Create Database Migrations
```python
# alembic/versions/xxx_add_ad_portal_tables.py
- ad_campaigns table
- ad_creatives table
- ad_targeting_rules table
- ad_performance_metrics table
- ad_platform_accounts table
- ad_budget_allocation table
```

**Acceptance Criteria**:
- [ ] All tables created with proper indexes
- [ ] Foreign key relationships established
- [ ] Timestamps (created_at, updated_at) on all tables
- [ ] Migration runs without errors

### Task 1.2: Create SQLAlchemy Models
```python
# app/models/ad_campaign.py
- AdCampaign model
- AdCreative model
- AdTargetingRule model
- AdPerformanceMetric model
- AdPlatformAccount model
- AdBudgetAllocation model
```

**Acceptance Criteria**:
- [ ] All models inherit from Base
- [ ] Relationships defined (campaign → creatives, targeting rules)
- [ ] Enums for status, format, category
- [ ] Validation on required fields

### Task 1.3: Create Pydantic Schemas
```python
# app/schemas/ad_campaign.py
- AdCampaignCreate
- AdCampaignUpdate
- AdCampaignResponse
- AdCreativeCreate
- AdTargetingRuleCreate
- AdPerformanceMetricResponse
```

**Acceptance Criteria**:
- [ ] All schemas have proper validation
- [ ] Response schemas include nested relationships
- [ ] Enums properly defined
- [ ] Examples provided for API docs

---

## WEEK 2: BACKEND SERVICES

### Task 2.1: Create AdCampaignService
```python
# app/services/ad_campaign_service.py
- create_campaign(name, budget, start_date, end_date, user_id)
- get_campaign(campaign_id)
- list_campaigns(user_id, status)
- update_campaign(campaign_id, **kwargs)
- delete_campaign(campaign_id)
- get_campaign_status(campaign_id)
```

**Acceptance Criteria**:
- [ ] CRUD operations working
- [ ] Budget validation (> 0)
- [ ] Date validation (end > start)
- [ ] User ownership verified
- [ ] 80% test coverage

### Task 2.2: Create GoogleAdsService
```python
# app/services/google_ads_service.py
- authenticate(client_id, client_secret, refresh_token)
- create_campaign_on_google(campaign_data)
- get_campaign_status(google_campaign_id)
- pause_campaign(google_campaign_id)
- delete_campaign(google_campaign_id)
- get_performance_metrics(google_campaign_id, date_range)
```

**Acceptance Criteria**:
- [ ] OAuth token management
- [ ] Campaign creation on Google Ads
- [ ] Error handling for API failures
- [ ] Retry logic (3 attempts)
- [ ] 80% test coverage

### Task 2.3: Create AdTargetingService
```python
# app/services/ad_targeting_service.py
- add_targeting_rule(campaign_id, category, dimension, value, operator)
- get_targeting_rules(campaign_id)
- update_targeting_rule(rule_id, **kwargs)
- delete_targeting_rule(rule_id)
- validate_targeting_combination(rules)
- build_google_targeting(rules)
```

**Acceptance Criteria**:
- [ ] Targeting rules CRUD
- [ ] Validation of dimension values
- [ ] Conversion to Google Ads format
- [ ] Support for include/exclude operators
- [ ] 80% test coverage

### Task 2.4: Create AdPerformanceService
```python
# app/services/ad_performance_service.py
- fetch_metrics_from_google(google_campaign_id, date_range)
- store_metrics(campaign_id, metrics_data)
- get_campaign_metrics(campaign_id)
- get_metrics_by_category(campaign_id, category)
- calculate_roi(campaign_id)
- export_metrics_csv(campaign_id)
```

**Acceptance Criteria**:
- [ ] Metrics fetched from Google Ads API
- [ ] Metrics stored in database
- [ ] ROI calculation accurate
- [ ] CSV export working
- [ ] 80% test coverage

### Task 2.5: Create AdBudgetService
```python
# app/services/ad_budget_service.py
- allocate_budget(campaign_id, platform, daily_budget)
- track_spend(campaign_id, amount)
- check_budget_remaining(campaign_id)
- enforce_budget_limit(campaign_id)
- send_budget_alert(campaign_id, threshold)
```

**Acceptance Criteria**:
- [ ] Budget allocation working
- [ ] Spend tracking accurate
- [ ] Budget enforcement prevents overspend
- [ ] Alerts sent at 80%, 100%
- [ ] 80% test coverage

---

## WEEK 3: API ENDPOINTS

### Task 3.1: Create Campaign Endpoints
```python
# app/api/admin/ads_router.py
POST   /api/admin/ads/campaigns
GET    /api/admin/ads/campaigns
GET    /api/admin/ads/campaigns/{id}
PUT    /api/admin/ads/campaigns/{id}
DELETE /api/admin/ads/campaigns/{id}
```

**Acceptance Criteria**:
- [ ] All endpoints return correct status codes
- [ ] Request validation working
- [ ] Response format matches schema
- [ ] Error handling for invalid inputs
- [ ] Admin-only access control

### Task 3.2: Create Creative Endpoints
```python
POST   /api/admin/ads/campaigns/{id}/creatives
PUT    /api/admin/ads/creatives/{id}
DELETE /api/admin/ads/creatives/{id}
```

**Acceptance Criteria**:
- [ ] Creative CRUD working
- [ ] Image upload validation
- [ ] CTA URL validation
- [ ] Format validation (banner only for Phase 1)

### Task 3.3: Create Targeting Endpoints
```python
POST   /api/admin/ads/campaigns/{id}/targeting
GET    /api/admin/ads/campaigns/{id}/targeting
PUT    /api/admin/ads/targeting/{id}
DELETE /api/admin/ads/targeting/{id}
```

**Acceptance Criteria**:
- [ ] Targeting rule CRUD working
- [ ] Dimension validation
- [ ] Operator validation (include/exclude)
- [ ] Rules properly linked to campaign

### Task 3.4: Create Performance Endpoints
```python
GET    /api/admin/ads/performance/{id}
GET    /api/admin/ads/performance/{id}/export
```

**Acceptance Criteria**:
- [ ] Performance metrics returned
- [ ] CSV export working
- [ ] Date range filtering
- [ ] Metrics accurate

### Task 3.5: Create Platform Connection Endpoint
```python
POST   /api/admin/ads/accounts/connect/google
GET    /api/admin/ads/accounts
DELETE /api/admin/ads/accounts/{id}
```

**Acceptance Criteria**:
- [ ] OAuth flow working
- [ ] Token stored securely (encrypted)
- [ ] Account list showing connected platforms
- [ ] Disconnect working

### Task 3.6: Create Campaign Launch Endpoint
```python
POST   /api/admin/ads/campaigns/{id}/launch
```

**Acceptance Criteria**:
- [ ] Campaign validated before launch
- [ ] Campaign created on Google Ads
- [ ] Status updated to "active"
- [ ] Performance tracking started
- [ ] Error handling for API failures

---

## WEEK 4: FRONTEND & TESTING

### Task 4.1: Create Campaign Dashboard
```html
# templates/admin/ads_dashboard.html
- Campaign list (table)
- Campaign status (active, paused, draft)
- Budget display
- Performance summary
- Create campaign button
```

**Acceptance Criteria**:
- [ ] Campaigns displayed in table
- [ ] Status badges showing correctly
- [ ] Budget progress bars
- [ ] Responsive design
- [ ] Dark mode support

### Task 4.2: Create Campaign Builder
```html
# templates/admin/ads_campaign_builder.html
- Campaign name input
- Budget input
- Start/end date picker
- Creative upload
- Targeting rule builder
- Launch button
```

**Acceptance Criteria**:
- [ ] Form validation working
- [ ] Image upload working
- [ ] Date picker working
- [ ] Targeting rules added/removed
- [ ] Launch button triggers API

### Task 4.3: Create Targeting Rule Builder
```html
# templates/admin/ads_targeting_builder.html
- Category selector (demographic, geographic)
- Dimension selector (age, gender, country, etc.)
- Value input
- Operator selector (include, exclude)
- Add/remove rule buttons
```

**Acceptance Criteria**:
- [ ] Dynamic dimension options based on category
- [ ] Value validation
- [ ] Rules displayed in list
- [ ] Remove rule working

### Task 4.4: Create Performance Dashboard
```html
# templates/admin/ads_performance.html
- Campaign name
- Performance metrics (impressions, clicks, conversions)
- Charts (impressions over time, CTR, CPA)
- Export button
- Date range selector
```

**Acceptance Criteria**:
- [ ] Metrics displayed accurately
- [ ] Charts rendering correctly
- [ ] Export to CSV working
- [ ] Date range filtering working

### Task 4.5: Create Google OAuth Flow
```javascript
# static/js/admin/ads-platform-connector.js
- Google OAuth button
- Redirect to Google consent screen
- Handle callback
- Store token securely
- Display connected status
```

**Acceptance Criteria**:
- [ ] OAuth flow working end-to-end
- [ ] Token stored in database
- [ ] Connected status displayed
- [ ] Disconnect working

### Task 4.6: Unit Tests
```python
# tests/unit/services/test_ad_campaign_service.py
# tests/unit/services/test_google_ads_service.py
# tests/unit/services/test_ad_targeting_service.py
# tests/unit/services/test_ad_performance_service.py
# tests/unit/services/test_ad_budget_service.py
```

**Acceptance Criteria**:
- [ ] 80% code coverage
- [ ] All CRUD operations tested
- [ ] Error cases tested
- [ ] Validation tested

### Task 4.7: Integration Tests
```python
# tests/integration/test_ad_campaign_api.py
- Campaign creation → launch → metrics
- Targeting rules applied correctly
- Budget enforcement working
- Performance metrics synced
```

**Acceptance Criteria**:
- [ ] Full workflow tested
- [ ] API responses correct
- [ ] Database state correct
- [ ] Google Ads integration working

### Task 4.8: E2E Tests
```python
# tests/e2e/test_ad_portal_flow.py
- Admin logs in
- Creates campaign
- Adds creative
- Adds targeting rules
- Launches campaign
- Views performance
- Exports metrics
```

**Acceptance Criteria**:
- [ ] Full user journey working
- [ ] All UI elements functional
- [ ] Data persisted correctly
- [ ] Performance metrics accurate

### Task 4.9: Manual Testing
- [ ] Test in Google Ads sandbox
- [ ] Verify campaign creation
- [ ] Verify targeting rules applied
- [ ] Verify metrics synced
- [ ] Test error scenarios

**Acceptance Criteria**:
- [ ] All features working as expected
- [ ] No UI bugs
- [ ] Error messages clear
- [ ] Performance acceptable

---

## DELIVERABLES

### Code
- [ ] Database migrations
- [ ] SQLAlchemy models
- [ ] Pydantic schemas
- [ ] Backend services (5 services)
- [ ] API endpoints (6 endpoints)
- [ ] Frontend templates (5 templates)
- [ ] JavaScript modules (2 modules)

### Tests
- [ ] Unit tests (80% coverage)
- [ ] Integration tests (full workflow)
- [ ] E2E tests (user journey)
- [ ] Manual test results

### Documentation
- [ ] API documentation (OpenAPI)
- [ ] Setup guide (Google OAuth)
- [ ] User guide (campaign creation)
- [ ] Troubleshooting guide

### Deployment
- [ ] Database migrations applied
- [ ] Environment variables configured
- [ ] Google Ads API credentials set up
- [ ] Staging deployment verified

---

## SUCCESS CRITERIA

- [ ] Campaign creation: < 2 minutes
- [ ] Launch to Google: < 30 seconds
- [ ] Performance metrics: Real-time sync
- [ ] Targeting accuracy: 95%+
- [ ] API uptime: 99%+
- [ ] Test coverage: 80%+
- [ ] Zero critical bugs
- [ ] All acceptance criteria met

---

## DEPENDENCIES

### External
- Google Ads API v15+
- Google OAuth 2.0

### Internal
- Payment service (budget debit)
- User service (admin verification)
- Email service (alerts)

### Libraries
```
google-ads==22.0.0
google-auth-oauthlib==1.1.0
google-auth-httplib2==0.2.0
```

---

## RISKS & MITIGATION

| Risk | Mitigation |
|------|-----------|
| Google API rate limits | Implement exponential backoff, cache responses |
| OAuth token expiry | Refresh token before expiry, handle 401 errors |
| Budget overrun | Daily budget caps, manual approval required |
| Performance metrics delay | Async sync job, cache metrics, show last known value |
