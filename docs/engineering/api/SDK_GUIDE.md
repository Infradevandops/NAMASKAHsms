# Vrenum SDK Guide

**Version**: 4.9.0  
**Last Updated**: November 28, 2026  
**Status**: Current Implementation  
**Supported Languages**: Python, JavaScript/TypeScript

---

## Overview

The Vrenum SDK provides a simple, unified interface for SMS verification, voice verification, and number rentals across multiple providers (TextVerified, 5sim, Telnyx, PVAPins).

### Key Features
- ✅ Multi-provider abstraction (provider switching transparent to client)
- ✅ Automatic polling for SMS/voice codes
- ✅ Automatic retry with exponential backoff
- ✅ Idempotency support
- ✅ Type-safe (TypeScript support)
- ✅ Async/await support

---

## Installation

### Python

```bash
pip install vrenum
```

**Requirements**: Python 3.8+

### JavaScript/TypeScript

```bash
npm install @vrenum/sdk
# or
yarn add @vrenum/sdk
```

**Requirements**: Node.js 14+

---

## Authentication

### Get API Key

1. Log in to https://vrenum.app
2. Go to **Settings → API Keys**
3. Click **Generate New Key**
4. Copy the key (you only see it once!)

### Initialize Client

#### Python

```python
import vrenum

client = vrenum.Client(api_key="vr_...")
```

#### JavaScript

```javascript
import { VrenumClient } from '@vrenum/sdk';

const client = new VrenumClient({ apiKey: 'vr_...' });
```

---

## Verification

### Create Verification

Create a verification request for SMS or voice codes.

#### Python

```python
# SMS verification
session = await client.verify(
    service="telegram",
    country="US",
    capability="sms"  # or "voice" or "sms_and_voice"
)

print(session.verification_id)   # UUID
print(session.phone_number)      # "+17025551234"
print(session.sms_code)          # "123456" (when received)
print(session.cost)              # 2.63 (credits charged)
```

#### JavaScript

```javascript
// SMS verification
const session = await client.verify('telegram', {
  country: 'US',
  capability: 'sms'  // or 'voice' or 'sms_and_voice'
});

console.log(session.verificationId);   // UUID
console.log(session.phoneNumber);      // "+17025551234"
console.log(session.smsCode);          // "123456" (when received)
console.log(session.cost);             // 2.63
```

### With Area Code

Request a specific area code (best-effort, fallback if unavailable).

#### Python

```python
session = await client.verify(
    service="whatsapp",
    country="US",
    area_code="212"  # New York
)
```

#### JavaScript

```javascript
const session = await client.verify('whatsapp', {
  country: 'US',
  areaCode: '212'  // New York
});
```

### With Carrier

Request a specific carrier (strict enforcement, fails if unavailable).

#### Python

```python
session = await client.verify(
    service="telegram",
    country="US",
    carrier="Verizon"
)
```

#### JavaScript

```javascript
const session = await client.verify('telegram', {
  country: 'US',
  carrier: 'Verizon'
});
```

### Polling Behavior

The SDK automatically polls for incoming codes:

- **Polling interval**: 2 seconds
- **Timeout**: 10 minutes
- **Max attempts**: 300
- **Returns when**: Code received OR timeout

#### Python

```python
# Blocks until code arrives or timeout
session = await client.verify("telegram", country="US")

if session.sms_code:
    print(f"Code: {session.sms_code}")
else:
    print("Timeout - no code received")
```

#### JavaScript

```javascript
// Blocks until code arrives or timeout
const session = await client.verify('telegram', { country: 'US' });

if (session.smsCode) {
  console.log(`Code: ${session.smsCode}`);
} else {
  console.log('Timeout - no code received');
}
```

### Get Verification Status

Check status without polling.

#### Python

```python
status = await client.verifications.details(verification_id)

print(status.status)      # "pending" | "completed" | "failed" | "expired"
print(status.sms_code)    # "123456" or None
print(status.sms_text)    # Full SMS text or None
```

#### JavaScript

```javascript
const status = await client.verifications.details(verificationId);

console.log(status.status);    // "pending" | "completed" | "failed" | "expired"
console.log(status.smsCode);   // "123456" or null
console.log(status.smsText);   // Full SMS text or null
```

### Cancel Verification

Cancel and get refund (if eligible).

#### Python

```python
result = await client.verifications.cancel(verification_id)

print(result.refunded)  # True/False
print(result.reason)    # Refund reason
```

#### JavaScript

```javascript
const result = await client.verifications.cancel(verificationId);

console.log(result.refunded);  // true/false
console.log(result.reason);    // Refund reason
```

### Reuse Number

Reuse the same number for another verification ($0.25 surcharge).

#### Python

```python
reuse_session = await client.verifications.reuse(verification_id)

print(reuse_session.phone_number)  # Same number
print(reuse_session.cost)          # 0.25 (reuse fee)
```

#### JavaScript

```javascript
const reuseSession = await client.verifications.reuse(verificationId);

console.log(reuseSession.phoneNumber);  // Same number
console.log(reuseSession.cost);         // 0.25 (reuse fee)
```

---

## Rentals

Rent a number for a period to receive multiple messages.

### Create Rental

#### Python

```python
rental = await client.rentals.create(
    service="telegram",
    country="US",
    duration="1d"  # "1d" | "3d" | "7d" | "14d" | "30d" | "90d"
)

print(rental.rental_id)      # UUID
print(rental.phone_number)   # "+17025551234"
print(rental.expires_at)     # ISO 8601 timestamp
print(rental.cost)           # 15.00 (credits charged)
```

#### JavaScript

```javascript
const rental = await client.rentals.create('telegram', {
  country: 'US',
  duration: '1d'  // "1d" | "3d" | "7d" | "14d" | "30d" | "90d"
});

console.log(rental.rentalId);      // UUID
console.log(rental.phoneNumber);   // "+17025551234"
console.log(rental.expiresAt);     // ISO 8601 timestamp
console.log(rental.cost);          // 15.00
```

### Get Rental Status

#### Python

```python
status = await client.rentals.details(rental_id)

print(status.status)        # "active" | "expired" | "cancelled"
print(status.phone_number)  # "+17025551234"
print(status.expires_at)    # ISO 8601 timestamp
```

#### JavaScript

```javascript
const status = await client.rentals.details(rentalId);

console.log(status.status);        // "active" | "expired" | "cancelled"
console.log(status.phoneNumber);   // "+17025551234"
console.log(status.expiresAt);     // ISO 8601 timestamp
```

### Get Messages

Retrieve all messages received on the rental number.

#### Python

```python
messages = await client.rentals.messages(rental_id)

for msg in messages:
    print(f"From: {msg.sender}")
    print(f"Text: {msg.text}")
    print(f"Received: {msg.received_at}")
```

#### JavaScript

```javascript
const messages = await client.rentals.messages(rentalId);

messages.forEach(msg => {
  console.log(`From: ${msg.sender}`);
  console.log(`Text: ${msg.text}`);
  console.log(`Received: ${msg.receivedAt}`);
});
```

### Cancel Rental

#### Python

```python
result = await client.rentals.cancel(rental_id)

print(result.refunded)  # True/False
```

#### JavaScript

```javascript
const result = await client.rentals.cancel(rentalId);

console.log(result.refunded);  // true/false
```

---

## Account

### Get Balance

#### Python

```python
balance = await client.balance()

print(f"Credits: {balance}")  # 50.00
```

#### JavaScript

```javascript
const balance = await client.balance();

console.log(`Credits: ${balance}`);  // 50.00
```

### Get Services

List available services with pricing.

#### Python

```python
services = await client.services(country="US")

for service in services:
    print(f"{service.name}: ${service.price}")
    print(f"  Capability: {service.capability}")
    print(f"  Available: {service.available}")
    print(f"  ETA: {service.estimated_seconds}s")
```

#### JavaScript

```javascript
const services = await client.services({ country: 'US' });

services.forEach(service => {
  console.log(`${service.name}: $${service.price}`);
  console.log(`  Capability: ${service.capability}`);
  console.log(`  Available: ${service.available}`);
  console.log(`  ETA: ${service.estimatedSeconds}s`);
});
```

### Get Countries

#### Python

```python
countries = await client.countries()

for country in countries:
    print(f"{country.code}: {country.name}")
```

#### JavaScript

```javascript
const countries = await client.countries();

countries.forEach(country => {
  console.log(`${country.code}: ${country.name}`);
});
```

---

## Error Handling

### Python

```python
try:
    session = await client.verify("telegram", country="US")
except vrenum.InsufficientCreditsError:
    print("Not enough credits")
except vrenum.ServiceUnavailableError:
    print("Service temporarily unavailable")
except vrenum.TimeoutError:
    print("Verification timed out")
except vrenum.VrenumError as e:
    print(f"Error: {e}")
```

### JavaScript

```javascript
try {
  const session = await client.verify('telegram', { country: 'US' });
} catch (error) {
  if (error instanceof vrenum.InsufficientCreditsError) {
    console.log('Not enough credits');
  } else if (error instanceof vrenum.ServiceUnavailableError) {
    console.log('Service temporarily unavailable');
  } else if (error instanceof vrenum.TimeoutError) {
    console.log('Verification timed out');
  } else {
    console.log(`Error: ${error.message}`);
  }
}
```

---

## Retry Policy

The SDK automatically retries failed requests:

| Operation | Attempts | Backoff |
|-----------|----------|---------|
| `verify()` purchase | 1 | — |
| `verify()` status poll | 3 | 2s, 4s, 8s |
| `rentals.create()` | 1 | — |
| `rentals.messages()` | 3 | 1s, 2s, 4s |
| `balance()` | 3 | 1s, 2s, 4s |
| `services()` | 3 | 1s, 2s, 4s |

**Note**: Purchase operations never retry to prevent double-charging.

---

## Idempotency

All purchase operations support idempotency keys:

#### Python

```python
session = await client.verify(
    "telegram",
    country="US",
    idempotency_key="550e8400-e29b-41d4-a716-446655440000"
)
```

#### JavaScript

```javascript
const session = await client.verify('telegram', {
  country: 'US',
  idempotencyKey: '550e8400-e29b-41d4-a716-446655440000'
});
```

Duplicate requests with the same key within 24 hours return the cached response.

---

## Webhooks

Receive real-time notifications for verification and rental events.

### Setup

1. Go to **Settings → Webhooks**
2. Enter your webhook URL
3. Copy the signing secret

### Verify Signature

#### Python

```python
import hmac
import hashlib

def verify_webhook(body, signature, secret):
    expected = hmac.new(
        secret.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected)
```

#### JavaScript

```javascript
import crypto from 'crypto';

function verifyWebhook(body, signature, secret) {
  const expected = crypto
    .createHmac('sha256', secret)
    .update(body)
    .digest('hex');
  return crypto.timingSafeEqual(
    Buffer.from(signature),
    Buffer.from(expected)
  );
}
```

### Events

```json
{
  "event": "verification.completed",
  "verification_id": "uuid",
  "phone_number": "+1XXXXXXXXXX",
  "service": "telegram",
  "sms_code": "123456",
  "sms_text": "Your Telegram code is 123456",
  "received_at": "2026-11-28T12:05:00Z"
}
```

**Event Types**:
- `verification.completed`
- `verification.failed`
- `verification.expired`
- `rental.message_received`
- `rental.expired`

---

## Best Practices

1. **Store API keys securely** — Use environment variables, not hardcoded
2. **Handle timeouts gracefully** — Provide fallback options
3. **Implement retry logic** — SDK retries automatically, but handle edge cases
4. **Monitor balance** — Check balance before operations
5. **Use idempotency keys** — For critical operations
6. **Verify webhooks** — Always verify signatures
7. **Cache services list** — Services don't change frequently
8. **Handle errors explicitly** — Don't silently fail

---

## Support

- **Documentation**: https://vrenum.app/docs
- **Email**: support@vrenum.app
- **GitHub**: https://github.com/Infradevandops/NAMASKAHsms
- **Issues**: https://github.com/Infradevandops/NAMASKAHsms/issues

---

## Changelog

### v4.9.0 (November 28, 2026)
- ✅ Added SMS and voice verification
- ✅ Added number rentals
- ✅ Added automatic polling
- ✅ Added retry policy
- ✅ Added idempotency support
- ✅ Added webhook support
- ✅ Python and JavaScript SDKs

---

**Ready to get started? [Sign up for free](https://vrenum.app)**
