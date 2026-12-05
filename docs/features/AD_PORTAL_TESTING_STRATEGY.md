# AD PORTAL TESTING STRATEGY

**Document**: Testing approach for precision ad portal
**Scope**: All 6 phases
**Duration**: 24 weeks

---

## TESTING ENVIRONMENTS

### Development (Dev)
- **Budget**: $0
- **Platforms**: Sandbox only
- **Purpose**: Feature development
- **Data**: Mock data, test accounts
- **Frequency**: Continuous

### Staging
- **Budget**: $50-100
- **Platforms**: Sandbox + test accounts
- **Purpose**: Pre-production validation
- **Data**: Realistic data, test campaigns
- **Frequency**: Weekly

### Production
- **Budget**: $200-500+
- **Platforms**: Live
- **Purpose**: Real campaigns
- **Data**: Real user data
- **Frequency**: Ongoing

---

## PHASE 1 TESTING (Week 4)

### Unit Tests

#### AdCampaignService Tests
```python
# tests/unit/services/test_ad_campaign_service.py
- test_create_campaign_valid_data()
- test_create_campaign_invalid_budget()
- test_create_campaign_invalid_dates()
- test_get_campaign_exists()
- test_get_campaign_not_found()
- test_list_campaigns_by_user()
- test_update_campaign_status()
- test_delete_campaign()
- test_campaign_ownership_verification()
```

**Coverage Target**: 85%
**Execution**: `pytest tests/unit/services/test_ad_campaign_service.py`

#### GoogleAdsService Tests
```python
# tests/unit/services/test_google_ads_service.py
- test_authenticate_valid_token()
- test_authenticate_invalid_token()
- test_create_campaign_on_google()
- test_create_campaign_api_error()
- test_get_campaign_status()
- test_pause_campaign()
- test_delete_campaign()
- test_get_performance_metrics()
- test_retry_logic_on_failure()
- test_token_refresh()
```

**Coverage Target**: 85%
**Execution**: `pytest tests/unit/services/test_google_ads_service.py`

#### AdTargetingService Tests
```python
# tests/unit/services/test_ad_targeting_service.py
- test_add_targeting_rule_valid()
- test_add_targeting_rule_invalid_dimension()
- test_add_targeting_rule_invalid_value()
- test_get_targeting_rules()
- test_update_targeting_rule()
- test_delete_targeting_rule()
- test_validate_targeting_combination()
- test_build_google_targeting_format()
- test_include_exclude_operators()
```

**Coverage Target**: 85%
**Execution**: `pytest tests/unit/services/test_ad_targeting_service.py`

#### AdPerformanceService Tests
```python
# tests/unit/services/test_ad_performance_service.py
- test_fetch_metrics_from_google()
- test_store_metrics_in_db()
- test_get_campaign_metrics()
- test_get_metrics_by_category()
- test_calculate_roi()
- test_export_metrics_csv()
- test_metrics_accuracy()
```

**Coverage Target**: 85%
**Execution**: `pytest tests/unit/services/test_ad_performance_service.py`

#### AdBudgetService Tests
```python
# tests/unit/services/test_ad_budget_service.py
- test_allocate_budget()
- test_track_spend()
- test_check_budget_remaining()
- test_enforce_budget_limit()
- test_send_budget_alert_80_percent()
- test_send_budget_alert_100_percent()
- test_prevent_overspend()
```

**Coverage Target**: 85%
**Execution**: `pytest tests/unit/services/test_ad_budget_service.py`

### Integration Tests

#### Campaign API Integration
```python
# tests/integration/test_ad_campaign_api.py
- test_create_campaign_api()
- test_list_campaigns_api()
- test_get_campaign_api()
- test_update_campaign_api()
- test_delete_campaign_api()
- test_campaign_status_transitions()
```

**Execution**: `pytest tests/integration/test_ad_campaign_api.py`

#### Google Ads Integration
```python
# tests/integration/test_google_ads_integration.py
- test_campaign_creation_on_google()
- test_targeting_rules_applied()
- test_metrics_synced_from_google()
- test_budget_enforcement()
- test_campaign_pause_on_google()
```

**Execution**: `pytest tests/integration/test_google_ads_integration.py`

#### Full Workflow Integration
```python
# tests/integration/test_ad_portal_workflow.py
- test_create_campaign_with_creatives()
- test_add_targeting_rules()
- test_launch_campaign_to_google()
- test_fetch_performance_metrics()
- test_export_metrics()
```

**Execution**: `pytest tests/integration/test_ad_portal_workflow.py`

### E2E Tests

#### User Journey
```python
# tests/e2e/test_ad_portal_e2e.py
- test_admin_login()
- test_navigate_to_ads_portal()
- test_create_campaign_form()
- test_upload_creative()
- test_add_targeting_rules_ui()
- test_launch_campaign()
- test_view_performance_dashboard()
- test_export_metrics_csv()
```

**Execution**: `pytest tests/e2e/test_ad_portal_e2e.py`

### Manual Testing

#### Sandbox Testing
- [ ] Create campaign in Google Ads sandbox
- [ ] Verify campaign appears in Vrenum portal
- [ ] Add targeting rules
- [ ] Verify rules applied in Google Ads
- [ ] Check performance metrics sync
- [ ] Test budget enforcement
- [ ] Test campaign pause/resume
- [ ] Test campaign deletion

#### UI/UX Testing
- [ ] Campaign form validation
- [ ] Error messages clear
- [ ] Loading states visible
- [ ] Responsive design (mobile, tablet, desktop)
- [ ] Dark mode support
- [ ] Accessibility (keyboard navigation, screen readers)

#### Error Scenario Testing
- [ ] Invalid budget (negative, zero)
- [ ] Invalid dates (end before start)
- [ ] Missing required fields
- [ ] Google API timeout
- [ ] Network disconnection
- [ ] Invalid OAuth token
- [ ] Budget overrun attempt

### Test Execution Plan

**Week 4, Day 1-2**: Unit tests
```bash
pytest tests/unit/services/ -v --cov=app/services --cov-report=html
```

**Week 4, Day 3**: Integration tests
```bash
pytest tests/integration/test_ad_campaign_api.py -v
pytest tests/integration/test_google_ads_integration.py -v
```

**Week 4, Day 4**: E2E tests
```bash
pytest tests/e2e/test_ad_portal_e2e.py -v
```

**Week 4, Day 5**: Manual testing
- Sandbox testing (2 hours)
- UI/UX testing (2 hours)
- Error scenario testing (2 hours)

### Test Results

**Target Coverage**: 80%+
**Target Pass Rate**: 100%
**Target Execution Time**: < 5 minutes

---

## PHASE 2 TESTING (Week 8)

### New Test Cases

#### Multi-Platform Tests
```python
# tests/unit/services/test_meta_ads_service.py
# tests/unit/services/test_x_ads_service.py
- Platform-specific authentication
- Campaign creation on each platform
- Targeting rules conversion
- Performance metrics retrieval
```

#### Multi-Format Tests
```python
# tests/unit/services/test_ad_creative_service.py
- Video ad validation
- Native ad validation
- Profile ad validation
- Carousel ad validation
- Format-specific requirements
```

#### Advanced Targeting Tests
```python
# tests/unit/services/test_ad_targeting_advanced.py
- Behavioral targeting
- Interest-based targeting
- Contextual targeting
- Lookalike audiences
- Custom audience upload
```

### Integration Tests

#### Multi-Platform Campaign
```python
# tests/integration/test_multi_platform_campaign.py
- Create campaign on Google + Meta + X
- Verify all platforms receive campaign
- Verify targeting rules applied on all platforms
- Verify metrics synced from all platforms
```

#### Format Compatibility
```python
# tests/integration/test_format_compatibility.py
- Video ad on YouTube
- Video ad on Meta
- Native ad on Google
- Profile ad on Meta
- Carousel ad on Instagram
```

### Sandbox Testing

**Budget**: $50
- [ ] Create test campaign on Meta sandbox
- [ ] Create test campaign on X sandbox
- [ ] Test video ad format
- [ ] Test native ad format
- [ ] Test profile ad format
- [ ] Verify metrics from all platforms
- [ ] Test multi-platform campaign

### Test Results

**Target Coverage**: 80%+
**Target Pass Rate**: 100%
**Budget Spent**: $50 (test accounts)

---

## PHASE 3 TESTING (Week 12)

### Analytics Tests

#### Category-Level Metrics
```python
# tests/unit/services/test_ad_analytics_service.py
- Metrics by demographic category
- Metrics by geographic category
- Metrics by behavioral category
- Metrics by interest category
- Metrics by platform
- Metrics by format
```

#### Performance Optimization
```python
# tests/unit/services/test_ad_optimization_service.py
- Identify high-performing categories
- Identify low-performing categories
- Auto-pause underperforming segments
- Recommend budget reallocation
- A/B testing framework
```

### Load Testing

#### Concurrent Campaigns
```python
# tests/load/test_ad_portal_load.py
- 100 concurrent campaigns
- 1000 concurrent campaigns
- Performance metrics query time
- API response time under load
```

**Tool**: Locust
```bash
locust -f tests/load/locustfile.py --host=http://localhost:8000
```

### Live Testing

**Budget**: $100
- [ ] Create small campaign on Google Ads
- [ ] Create small campaign on Meta
- [ ] Create small campaign on X
- [ ] Monitor performance metrics
- [ ] Test optimization recommendations
- [ ] Verify ROI calculations
- [ ] Test budget alerts

### Test Results

**Target Coverage**: 85%+
**Target Pass Rate**: 100%
**Budget Spent**: $100 (live campaigns)

---

## PHASE 4 TESTING (Week 16)

### Programmatic RTB Tests

#### RTB Bidding
```python
# tests/unit/services/test_rtb_service.py
- Bid calculation
- Bid submission
- Bid acceptance/rejection
- Real-time bidding logic
```

#### Website Placement Tests
```python
# tests/integration/test_website_placements.py
- Placement targeting accuracy
- Website-specific performance
- Placement-level metrics
- Cross-website performance comparison
```

### Live Testing

**Budget**: $200
- [ ] Create website takeover campaign
- [ ] Target specific websites
- [ ] Monitor placement performance
- [ ] Test RTB bidding
- [ ] Verify conversion tracking
- [ ] Test frequency capping
- [ ] Measure website-specific ROI

### Test Results

**Target Coverage**: 80%+
**Target Pass Rate**: 100%
**Budget Spent**: $200 (live campaigns)

---

## PHASE 5 TESTING (Week 20)

### Production Readiness Tests

#### Security Tests
```python
# tests/security/test_ad_portal_security.py
- Token encryption
- Access control (admin-only)
- GDPR compliance
- PII masking in logs
- SQL injection prevention
- XSS prevention
```

#### Load Tests
```bash
locust -f tests/load/locustfile.py --host=https://vrenum.app -u 1000 -r 100
```

#### Chaos Tests
```python
# tests/chaos/test_ad_portal_chaos.py
- Google API timeout
- Meta API failure
- X API rate limit
- Database connection loss
- Redis cache failure
- Network partition
```

### Monitoring Tests

#### Alerting
- [ ] Budget alert at 80%
- [ ] Budget alert at 100%
- [ ] Platform API error alert
- [ ] Low performance alert
- [ ] High CPA alert

#### Logging
- [ ] All admin actions logged
- [ ] API errors logged
- [ ] Performance metrics logged
- [ ] Budget transactions logged

### Live Testing

**Budget**: $300
- [ ] Full production deployment
- [ ] 24/7 monitoring
- [ ] Incident response testing
- [ ] Rollback testing
- [ ] Performance under load

### Test Results

**Target Coverage**: 85%+
**Target Pass Rate**: 100%
**Target Uptime**: 99.9%
**Budget Spent**: $300 (production campaigns)

---

## PHASE 6 TESTING (Week 24)

### ML Model Tests

#### Forecast Accuracy
```python
# tests/unit/ml/test_forecast_model.py
- Forecast accuracy: 85%+
- Forecast precision: 90%+
- Forecast recall: 80%+
- Backtesting on historical data
```

#### Auto-Optimization
```python
# tests/unit/ml/test_auto_optimization.py
- Auto-pause accuracy: 95%+
- Budget reallocation ROI: +20%
- Bid optimization accuracy: 90%+
```

### Live Testing

**Budget**: $500
- [ ] Deploy ML models to production
- [ ] Monitor forecast accuracy
- [ ] Monitor auto-optimization ROI
- [ ] Test autonomous campaigns
- [ ] Measure performance improvement

### Test Results

**Target Coverage**: 80%+
**Target Pass Rate**: 100%
**Target ML Accuracy**: 85%+
**Budget Spent**: $500 (production campaigns)

---

## CONTINUOUS TESTING

### Regression Tests
```bash
# Run before each deployment
pytest tests/unit/ tests/integration/ -v --cov=app --cov-report=html
```

### Smoke Tests
```bash
# Run every hour in production
pytest tests/smoke/test_ad_portal_smoke.py -v
```

### Performance Tests
```bash
# Run daily
pytest tests/performance/test_ad_portal_performance.py -v
```

---

## TEST METRICS

### Coverage
- **Target**: 80%+ overall
- **Unit tests**: 85%+
- **Integration tests**: 75%+
- **E2E tests**: 70%+

### Pass Rate
- **Target**: 100%
- **Acceptable**: 99%+

### Execution Time
- **Unit tests**: < 2 minutes
- **Integration tests**: < 5 minutes
- **E2E tests**: < 10 minutes
- **Full suite**: < 20 minutes

### Budget Efficiency
- **Phase 1**: $0 (sandbox)
- **Phase 2**: $50 (test accounts)
- **Phase 3**: $100 (small live)
- **Phase 4**: $200 (website takeovers)
- **Phase 5**: $300 (production)
- **Phase 6**: $500 (full production)
- **Total**: $1,150

---

## TESTING CHECKLIST

### Pre-Deployment
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] All E2E tests passing
- [ ] Code coverage 80%+
- [ ] No critical bugs
- [ ] Security tests passing
- [ ] Performance tests passing
- [ ] Manual testing completed

### Post-Deployment
- [ ] Smoke tests passing
- [ ] Monitoring alerts configured
- [ ] Logging working
- [ ] Performance acceptable
- [ ] No errors in Sentry
- [ ] User feedback positive

---

## CONCLUSION

This testing strategy ensures:
- ✅ 80%+ code coverage
- ✅ 100% test pass rate
- ✅ Production-ready quality
- ✅ Minimal budget waste
- ✅ Rapid feedback loops
- ✅ Continuous improvement
