# Sprint P: Telegram Bot E2E Tests & Homepage Chatbot

**Status**: 📋 PLANNED
**Priority**: P0 — User support & engagement
**Target**: December 2-3, 2026
**Estimated Duration**: 6-8 hours

---

## 🎯 OBJECTIVES

### Phase 1: Telegram Bot E2E Tests (2-3 hours)
- ✅ Complete end-to-end verification of @vrenum_sms_bot
- ✅ Test SMS forwarding flow
- ✅ Verify token linking mechanism
- ✅ Test user authentication

### Phase 2: Homepage Chatbot (4-5 hours)
- ✅ Design optimized chatbot UI
- ✅ Implement account-aware responses
- ✅ Support ticket creation
- ✅ User ID + Email collection
- ✅ Preset instructions
- ✅ Multi-service support

---

## 📋 PHASE 1: TELEGRAM BOT E2E TESTS

### Test Scenarios

**T-001: Bot Connection**
- [ ] User visits `/telegram` settings page
- [ ] Clicks "Connect @vrenum_sms_bot"
- [ ] Receives connection token
- [ ] Token stored in Redis (10-min TTL)

**T-002: Bot Authentication**
- [ ] User opens Telegram
- [ ] Sends `/start <token>` to @vrenum_sms_bot
- [ ] Bot verifies token against Redis
- [ ] Bot creates TelegramConnection record
- [ ] Token consumed (one-time use)

**T-003: SMS Forwarding**
- [ ] User creates SMS verification
- [ ] SMS code received on Vrenum number
- [ ] Bot forwards SMS to user's Telegram
- [ ] User receives code in Telegram chat

**T-004: Verification Completion**
- [ ] User enters code from Telegram
- [ ] Verification marked complete
- [ ] Bot sends confirmation message
- [ ] User can start new verification

**T-005: Disconnection**
- [ ] User clicks "Disconnect" on settings
- [ ] TelegramConnection deleted
- [ ] Bot stops forwarding SMS
- [ ] User can reconnect

### Test Files
- `tests/e2e/test_telegram_bot_e2e.py` (NEW)
- `tests/integration/test_telegram_integration.py` (NEW)

---

## 📋 PHASE 2: HOMEPAGE CHATBOT

### Chatbot Features

#### 1. User Authentication
**Criteria**: Email-based user identification
```
- User enters email on chatbot
- System verifies email against users table
- If verified: Show account-specific options
- If not verified: Show public options
```

#### 2. Account-Related Services
**For Authenticated Users**:
- [ ] View account balance
- [ ] Check verification history
- [ ] View current plan
- [ ] Upgrade plan
- [ ] Add credits
- [ ] View API keys (Pro+)
- [ ] Create support ticket
- [ ] Check ticket status

**For Public Users**:
- [ ] View pricing
- [ ] See supported services
- [ ] Learn about features
- [ ] Contact support

#### 3. Support Ticket Creation
**Fields**:
- [ ] User ID (auto-filled if authenticated)
- [ ] Email (auto-filled if authenticated)
- [ ] Subject
- [ ] Description
- [ ] Category (Bug, Feature, Billing, Other)
- [ ] Priority (Low, Medium, High)
- [ ] Attachment (optional)

**Workflow**:
1. User selects "Create Ticket"
2. Chatbot collects information
3. Ticket created in database
4. Confirmation sent to user
5. Support team notified

#### 4. Preset Instructions
**Available Commands**:
```
/help              - Show available commands
/balance           - Check account balance
/history           - View verification history
/plan              - View current plan
/upgrade           - Upgrade plan
/add_credits       - Add credits
/create_ticket     - Create support ticket
/status <ticket>   - Check ticket status
/services          - View supported services
/pricing           - View pricing
/contact           - Contact support
```

#### 5. Multi-Service Support
**Services Covered**:
- [ ] WhatsApp verification
- [ ] Telegram verification
- [ ] Google verification
- [ ] Discord verification
- [ ] Instagram verification
- [ ] Facebook verification
- [ ] Twitter verification
- [ ] TikTok verification
- [ ] Uber verification
- [ ] Amazon verification
- [ ] Netflix verification
- [ ] PayPal verification
- [ ] Coinbase verification
- [ ] Binance verification
- [ ] And 1,800+ more...

**Chatbot Capabilities**:
- [ ] Show service availability
- [ ] Display service pricing
- [ ] Explain verification process
- [ ] Provide troubleshooting tips
- [ ] Suggest alternatives

#### 6. Chatbot UI Design

**Layout**:
```
┌─────────────────────────────────┐
│  Vrenum Support Chat            │
│  (Powered by AI)                │
├─────────────────────────────────┤
│                                 │
│  Welcome! How can I help?       │
│                                 │
│  [Quick Actions]                │
│  ┌─────────────────────────────┐│
│  │ 💰 Check Balance            ││
│  │ 📋 View History             ││
│  │ 🎯 Create Ticket            ││
│  │ 📞 Contact Support          ││
│  └─────────────────────────────┘│
│                                 │
│  [Chat Input]                   │
│  ┌─────────────────────────────┐│
│  │ Type your question...       ││
│  │                    [Send]   ││
│  └─────────────────────────────┘│
└─────────────────────────────────┘
```

**Features**:
- [ ] Minimalist design
- [ ] Dark theme support
- [ ] Mobile responsive
- [ ] Keyboard accessible
- [ ] Quick action buttons
- [ ] Message history
- [ ] Typing indicators
- [ ] Read receipts

#### 7. Optimization

**Performance**:
- [ ] <100ms response time
- [ ] <50KB bundle size
- [ ] Lazy loading
- [ ] Message caching
- [ ] Connection pooling

**UX**:
- [ ] Conversational tone
- [ ] Clear instructions
- [ ] Error handling
- [ ] Fallback options
- [ ] Human escalation

---

## 📁 FILES TO CREATE

### Backend
- `app/api/core/chatbot.py` (200 lines)
- `app/services/chatbot_service.py` (300 lines)
- `app/services/ticket_service.py` (150 lines)
- `tests/e2e/test_telegram_bot_e2e.py` (200 lines)
- `tests/integration/test_telegram_integration.py` (150 lines)
- `tests/integration/test_chatbot_service.py` (200 lines)

### Frontend
- `templates/chatbot.html` (300 lines)
- `static/js/chatbot.js` (400 lines)
- `static/css/chatbot.css` (200 lines)

### Database
- `alembic/versions/sprint_p_chatbot_tables.py` (100 lines)

### Documentation
- `docs/engineering/TELEGRAM_BOT_E2E_TESTS.md`
- `docs/engineering/CHATBOT_DESIGN.md`
- `docs/engineering/CHATBOT_API.md`

---

## 📊 IMPLEMENTATION PLAN

### Day 1: Telegram Bot E2E Tests (2-3 hours)
1. **T-001**: Bot connection test (30 min)
2. **T-002**: Bot authentication test (30 min)
3. **T-003**: SMS forwarding test (45 min)
4. **T-004**: Verification completion test (30 min)
5. **T-005**: Disconnection test (15 min)

### Day 2: Homepage Chatbot (4-5 hours)
1. **Backend**: Chatbot service + API (2 hours)
2. **Frontend**: Chatbot UI + interactions (1.5 hours)
3. **Database**: Support tickets table (30 min)
4. **Testing**: Integration + E2E tests (1 hour)

---

## 🎯 SUCCESS CRITERIA

### Telegram Bot E2E
- [x] All 5 test scenarios passing
- [x] SMS forwarding working end-to-end
- [x] Token linking secure
- [x] User authentication verified

### Homepage Chatbot
- [x] Chatbot loads in <1s
- [x] Email authentication working
- [x] Support tickets created successfully
- [x] All preset commands functional
- [x] Mobile responsive
- [x] Accessibility compliant

---

## 📈 EXPECTED IMPACT

### User Engagement
- +30% support ticket creation
- +20% user retention
- +15% feature discovery

### Support Efficiency
- -40% support response time
- -50% repetitive questions
- +25% first-contact resolution

### Business
- Improved customer satisfaction
- Reduced support costs
- Increased user engagement

---

## 🚀 NEXT STEPS

1. ✅ Complete Sprint O Phase 3 (DONE)
2. 📋 Execute Sprint P Phase 1 (Telegram E2E)
3. 📋 Execute Sprint P Phase 2 (Chatbot)
4. 📋 Deploy to production
5. 📋 Monitor and optimize

---

**Status**: 📋 READY FOR EXECUTION
**Start Date**: December 2, 2026
**Target Completion**: December 3, 2026
