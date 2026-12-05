# Tier Management API

**Version**: 4.9.0
**Last Updated**: November 28, 2026
**Status**: Current Implementation

Manage user subscription tiers through web dashboard or API.


## Tier Types

**Freemium** - Free forever
- $2.63 per SMS
- No API access
- No special features
- Community support

**Pay-As-You-Go** - No monthly fee
- $2.63 per SMS
- Area code selection: +$0.25
- ISP filters: +$0.50
- No API access
- Community support

**Pro** - $25/month
- $15 monthly SMS credit
- 10 API keys included
- All features included
- Priority support
- Affiliate program access

**Custom** - $35/month
- $25 monthly SMS credit
- Unlimited API keys
- All features included
- Dedicated support
- Enhanced affiliate program


## Web Dashboard

**Access:** Go to /admin/tier-management (admin only)

**What you can do:**
- See how many users are on each tier
- Search for users by email
- Change a user's tier
- Update multiple users at once
- See which tiers are expiring soon


## API Endpoints

**Base URL:** `/api/tiers` or `/api/admin/tiers`

**Authentication:** Add JWT token to Authorization header

### Get Statistics
```
GET /api/tiers/stats
```
Shows user count for each tier.

### List Users by Tier
```
GET /api/tiers/users?tier=pro&limit=50
```
Shows users on specific tier.

### Get Current User Tier
```
GET /api/tiers/current
Auth: Required
```
Returns current user's tier information.

### Change User Tier (Admin)
```
POST /api/admin/tiers/users/{user_id}/tier
Auth: Admin required
Body: {"tier": "pro", "duration_days": 30}
```
Upgrades or downgrades a user.

### Bulk Update Tiers (Admin)
```
POST /api/admin/tiers/users/bulk/tier
Auth: Admin required
Body: {"user_ids": ["user1", "user2"], "tier": "pro", "duration_days": 30}
```
Updates multiple users at once.

### Reset User Tier (Admin)
```
DELETE /api/admin/tiers/users/{user_id}/tier
Auth: Admin required
```
Resets user back to Freemium.


## API Key Management

**Who can use:** Pro and Custom tier users only

### List Keys
```
GET /api/keys
Auth: Required
```
Shows user's API keys.

### Create Key
```
POST /api/keys/generate
Auth: Required
Body: {"name": "My API Key"}
```
Creates new API key. Save the key - you only see it once!

### Delete Key
```
DELETE /api/keys/{key_id}
Auth: Required
```
Removes an API key.

### Get Key Usage
```
GET /api/keys/{key_id}/usage
Auth: Required
```
Shows API key usage statistics.


## Feature Access

**Area Codes** - Requires Pay-As-You-Go or higher
```
GET /api/verification/area-codes/US
```

**Carrier Selection** - Requires Pro or higher
```
GET /api/verification/carriers/US
```


## Security

- Only admins can manage tiers
- All changes are logged
- Tier names are validated
- Duration limited to 90 days max
- Bulk operations limited to 1000 users


## Common Tasks

**Upgrade user to Pro for 30 days:**
Use web dashboard or POST to /users/{id}/tier with tier="pro" and duration_days=30

**Find expiring tiers:**
GET /expiring?days=7 shows tiers expiring in next 7 days

**Reset user to free tier:**
DELETE /users/{id}/tier


## Response Codes

- 200 = Success
- 400 = Bad request
- 403 = Admin access required
- 404 = User not found
- 500 = Server error


## System Details

**Database:** User tier stored in users.subscription_tier field
**Caching:** Tier checks cached for 60 seconds
**Performance:** Tier check takes less than 1ms
**Hierarchy:** custom > pro > payg > freemium
