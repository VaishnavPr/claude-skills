# Feature Flag & Gradual Rollout Patterns - Skill Source

## Skill Overview

This skill teaches production-grade feature flag and gradual rollout patterns for safe, zero-downtime deployments. It covers:

- **Deterministic user cohorts** (consistent hashing, not random per-request)
- **Flag architecture** (permanent vs temporary flags)
- **Monitoring gates** (safety checks before advancing rollout)
- **Canary coordination** (separating deployment from activation)
- **Graceful failover** (provider-aware fallback strategies)
- **Sunset strategies** (4-phase system decommissioning)

## Why This Skill?

### Problem
Most teams either:
- Deploy all-or-nothing (risky, no rollback path quick enough)
- Use random per-request flags (inconsistent UX: "card declined but worked before")
- Don't monitor metrics before advancing (flying blind at 10% → 50%)
- Struggle with provider failover (retry same = double decline; need fallback).
- Sunset systems via hard cutoff (user calls spike, need emergency revert)

### Solution
Industry best practices from high-reliability platforms:
- Banks (payment processing, zero-downtime migration)
- Cloud providers (AWS, Google, Azure multi-region systems)
- Fintech (Stripe, Square, payment system transitions)
- Platforms with 9+ nines uptime (gradual activation, instant rollback)

## Key Patterns Demonstrated

### 1. Deterministic Cohort Assignment
Use consistent hashing by user_id, not random per-request:
```python
hash(user_id) % 100 < flag_percentage
→ Same user always sees same variant (stable, predictable)
```

### 2. Monitoring Safety Gates
Don't advance rollout until data confirms safety:
- Success rates match (< 2% difference)
- Error distributions normalized
- Latency stable
- Revenue impact neutral

### 3. Staged Progression
1% → 10% → 50% → 100%, with 1-2 hour observation between steps.

### 4. Failover Architecture
Detect provider-specific errors (rate limit, timeout, region unavailable) and fall back atomically to secondary provider without breaking idempotency.

### 5. Sunset Lifecycle
Four-phase migration:
1. Stabilization (new users only)
2. Proactive migration (auto-migrate 50%, notify others)
3. Forced migration (grace period, support ready)
4. Decommission (code removed, flag kept for emergency)

## Demo

See real-world application in [chat.md](../../demos/feature-flag-rollout/chat.md):
- Payment system migrating from PayPal to Stripe
- Gradual user onboarding with success monitoring
- Safe sunset strategy for legacy system
- Monitoring dashboard setup

Output: [results.md](../../demos/feature-flag-rollout/result.md)

## Skill Source

### Canonical Reference
- [Stripe's incident playbook](https://stripe.com/en-in/blog-archive/engineering-reliability): Payment system resilience
- [Google Cloud: Gradual database migrations](https://cloud.google.com/architecture/patterns-for-zero-downtime-deployments): Canary + feature flag coordination
- [AWS: Deployment patterns](https://docs.aws.amazon.com/whitepapers/latest/microservices-on-aws/deployment-patterns.html): Rolling updates with monitoring gates

### Industry Practice
- **Amazon**: Deployments with feature flag gates; instant rollback on metric breach
- **Netflix**: Chaos engineering + feature flags for resilience
- **Facebook**: Gradual rollouts with monitoring (kill switch on SLO breach)
- **Square/Stripe**: Payment system migrations with dual-write, gradual cutover

### Related Skills in This Repository
- [cicd-pipeline-design](../../skills/cicd-pipeline-design/SKILL.md): CI/CD gates before flag activation
- [monitoring-observability](../../skills/monitoring-observability/SKILL.md): Setting up dashboards and alerts
- [incident-response](../../skills/incident-response/SKILL.md): Handling rollback failures
- [multi-dc-failover](../../skills/multi-dc-failover/SKILL.md): Geographic failover complementary to provider failover

## Implementation Quickstart

### 1. Set Up Flag Service
```python
# Use Redis for caching, remote config service for source of truth
flag_service = FeatureFlagService(
    remote_config=LaunchDarklyClient(),
    cache=RedisCache(ttl=300)
)
```

### 2. Implement Deterministic Cohorts
```python
def get_user_variant(user_id, flag_name):
    hash_val = int(md5(f"{user_id}:{flag_name}".encode()).hexdigest(), 16) % 100
    flag_pct = flag_service.get_percentage(flag_name)
    return "treatment" if hash_val < flag_pct else "control"
```

### 3. Create Monitoring Dashboard
Set up ClickHouse or Prometheus queries for:
- Success rate by variant
- Error distribution by provider
- Latency P95 by cohort
- Failover events

### 4. Deploy with Canary + Flag
```bash
# Canary: 5% traffic, flag OFF
deploy --canary --flag-percentage 0

# Wait 1 hour for infrastructure stability

# Activate: 1% traffic
update-flag --percentage 1

# Wait 1 hour, check metrics

# Continue: 10%, 50%, 100%
```

### 5. Define Rollback Trigger
```python
# Auto-revert if error rate > 10% OR success rate < 98%
if error_rate > 0.10 or success_rate < 0.98:
    flag_service.set_percentage(flag_name, 0)
    alert_on_call("Flag auto-reverted")
```

## When to Use

✅ **DO use this skill for:**
- Payment provider migrations
- Authentication provider changes
- Database schema migrations
- API versioning
- Breaking data changes
- High-traffic feature launches
- A/B testing with business impact

❌ **DON'T use for:**
- Simple bug fixes (direct deploy is safer)
- Low-traffic features (not worth flag overhead)
- Emergency hotfixes (no time for staged rollout)

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Same user sees different variants | Use deterministic hashing, not random |
| Metrics look good but errors spike at 50% | Diurnal patterns; test at different times of day |
| Failover rate too high | Provider issue; check provider status/rate limits |
| Can't rollback: flag change didn't take | Check flag service cache TTL; verify deployment |

## Questions?

- **How long between rollout steps?** 1-2 hours (catch diurnal patterns, allow observability).
- **What if I can't monitor?** Wait until you can; rushing risks incidents.
- **Can I do 1% → 100% immediately?** Only if: low traffic, not payment-critical, have instant rollback.
- **What about feature A/B tests?** Use percentage + demographic targeting; shorter timeline (1-2 weeks).

## Next Steps

1. [Set up monitoring dashboard](../../skills/monitoring-observability/SKILL.md)
2. [Define CI/CD gates for flag deployment](../../skills/cicd-pipeline-design/SKILL.md)
3. [Prepare incident runbook for rollback failure](../../skills/incident-response/SKILL.md)
4. [Review multi-region failover patterns](../../skills/multi-dc-failover/SKILL.md)
