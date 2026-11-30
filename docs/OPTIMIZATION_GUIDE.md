# Vrenum Query Optimization Guide

## Overview

This guide documents query optimization patterns used throughout the Vrenum codebase to prevent N+1 queries and improve performance.

## Problem: N+1 Queries

**Symptom**: 1 query to fetch users, then N queries to fetch each user's relationships.

```python
# ❌ BAD: N+1 query pattern
users = db.query(User).all()  # 1 query
for user in users:
    print(user.notifications)  # N additional queries!
```

**Root Cause**: By default, SQLAlchemy uses `lazy="select"` for relationships, which loads related objects on first access.

## Solution: Eager Loading Patterns

### Pattern 1: Use `joinedload()` for Single Relationships

```python
from sqlalchemy.orm import joinedload

# ✅ GOOD: Eager load with joinedload
users = db.query(User).options(
    joinedload(User.notifications),
    joinedload(User.balance_transactions)
).all()  # 1 query with LEFT OUTER JOIN
```

**When to use**:
- 1-to-many relationships
- Always need the relationship
- Relationship is not too large

### Pattern 2: Use `selectinload()` for Large Collections

```python
from sqlalchemy.orm import selectinload

# ✅ GOOD: Eager load with selectinload
users = db.query(User).options(
    selectinload(User.activities),  # Separate query
).all()  # 2 queries total (better than N+1)
```

**When to use**:
- 1-to-many relationships with large collections
- Relationship filtering needed later
- Large number of parent rows

### Pattern 3: Use `contains_eager()` for Filtered Relationships

```python
from sqlalchemy.orm import contains_eager

# ✅ GOOD: Eager load with filtering
user_with_verification = db.query(User).join(
    Verification
).filter(
    Verification.status == "completed"
).options(
    contains_eager(User.verifications)  # Only completed verifications
).all()
```

**When to use**:
- Need to filter the relationship
- Want efficient query with both parent and child filtering

### Pattern 4: Load Only Needed Columns

```python
from sqlalchemy.orm import load_only

# ✅ GOOD: Load only needed columns
users = db.query(User).options(
    load_only(User.email, User.id),  # Skip heavy columns like avatar_url
    joinedload(User.notifications).load_only(
        Notification.id,
        Notification.message
    )
).all()
```

**When to use**:
- Serializing to JSON (don't need all fields)
- Need to reduce memory usage
- Performance-critical endpoints

## Common Endpoints: Optimization Patterns

### Users List with Minimal Relationships

```python
# /api/users - Dashboard user list
users = db.query(User).options(
    load_only(
        User.id, User.email, User.subscription_tier,
        User.created_at, User.last_login
    ),
    selectinload(User.balance_transactions).load_only(
        BalanceTransaction.amount, BalanceTransaction.created_at
    )
).limit(100).all()
```

### Verifications with Phone and Pricing

```python
# /api/verifications - User verification history
verifications = db.query(Verification).filter(
    Verification.user_id == user_id
).options(
    joinedload(Verification.balance_transactions),  # Join refund TX
    load_only(
        Verification.id,
        Verification.phone_number,
        Verification.service_name,
        Verification.status,
        Verification.cost,
        Verification.created_at
    )
).order_by(Verification.created_at.desc()).limit(100).all()
```

### Complex Dashboard Query

```python
# /api/dashboard - Revenue, cohort, verification stats
from sqlalchemy import func

stats = db.query(
    func.count(Verification.id).label('total_verifications'),
    func.sum(Verification.cost).label('total_revenue'),
    Verification.status,
).filter(
    Verification.created_at >= date_range_start
).group_by(Verification.status).all()
```

## Caching Layer: Query Results

For expensive calculations, cache results instead of querying repeatedly:

```python
from app.core.cache import cache_manager

def get_user_stats(user_id: str):
    cache_key = f"user_stats:{user_id}"

    # Try cache first
    cached = cache_manager.get(cache_key)
    if cached:
        return cached

    # Query if not cached
    stats = db.query(...).filter(...).all()

    # Cache for 5 minutes
    cache_manager.set(cache_key, stats, ttl=300)
    return stats
```

**Cache Keys by TTL**:
- `user_tier`: 1 hour
- `service_pricing`: 24 hours
- `user_balance`: 5 minutes
- `verification_status`: 1 minute
- `default`: 30 minutes

## Performance Benchmarks

| Query Type | Before Optimization | After Optimization | Improvement |
|-----------|-------------------|------------------|------------|
| Fetch 100 users + notifications | 102 queries | 2 queries | 98% ✅ |
| Dashboard revenue calc | 50+ subqueries | 1 aggregation | 95% ✅ |
| Verification history with refunds | 101 queries | 2 queries | 98% ✅ |

## Tools & Monitoring

### Enable SQLAlchemy Query Logging

```python
# In development, enable query echo
engine = create_engine(DATABASE_URL, echo=True)
```

### Identify N+1 Queries

```python
from sqlalchemy import event
from app.core.logging import get_logger

logger = get_logger(__name__)

@event.listens_for(Engine, "before_cursor_execute")
def receive_before_cursor_execute(conn, cursor, statement, params, context, executemany):
    global query_count
    query_count += 1
    logger.debug(f"Query #{query_count}: {statement[:100]}")
```

### Automated Query Analysis

Run with SQLAlchemy's `Profiler`:

```bash
python -m cProfile -s cumtime your_script.py > profile.txt
```

## Checklist for Code Review

Before merging code with database queries:

- [ ] No N+1 queries (test with 100+ items)
- [ ] Relationships eager-loaded with `joinedload` or `selectinload`
- [ ] Only needed columns loaded with `load_only`
- [ ] Expensive calculations cached (TTL set appropriately)
- [ ] Pagination limits set (default 20, max 100)
- [ ] Indexes on common filter columns (created_at, user_id, status)
- [ ] Query time < 500ms for dashboard endpoints

## References

- [SQLAlchemy Eager Loading](https://docs.sqlalchemy.org/en/14/orm/loading_relationships.html)
- [Performance Tips](https://docs.sqlalchemy.org/en/14/faq/performance.html)
- [Profiling and Benchmarking](https://www.sqlalchemy.org/blog/2024/08/27/orm-performance-tips/)
