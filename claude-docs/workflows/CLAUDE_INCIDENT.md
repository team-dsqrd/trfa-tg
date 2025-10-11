# CLAUDE_INCIDENT.md - Incident Response

## Purpose
Incident management, response procedures, and postmortem process.

**Load with**: `CLAUDE_CORE.md` + `cross-cutting/CLAUDE_MONITORING.md`

---

## Incident Severity

```yaml
severity_levels:
  P0_critical:
    description: "Complete system outage"
    response_time: "Immediate"
    examples:
      - Production down
      - Data breach
      - Complete feature failure
  
  P1_high:
    description: "Major feature degradation"
    response_time: "15 minutes"
    examples:
      - Slow response times
      - Partial feature failure
      - High error rates
  
  P2_medium:
    description: "Minor feature issues"
    response_time: "1 hour"
    examples:
      - UI bugs
      - Non-critical errors
      - Performance degradation
  
  P3_low:
    description: "Cosmetic issues"
    response_time: "Next business day"
    examples:
      - Visual glitches
      - Minor inconsistencies
```

---

## Incident Response Process

### 1. Detection & Alert
```yaml
detection:
  - Automated monitoring alerts
  - User reports
  - Team discovery
  
initial_response:
  1. Acknowledge alert
  2. Assess severity
  3. Notify on-call team
  4. Create incident channel
```

### 2. Triage & Investigation
```yaml
triage:
  1. Gather information
  2. Check monitoring dashboards
  3. Review recent deployments
  4. Check error logs
  5. Identify impacted users/services
```

### 3. Mitigation
```yaml
mitigation_steps:
  immediate:
    - Rollback recent deployment
    - Disable problematic feature
    - Scale up resources
    - Clear caches
  
  temporary:
    - Deploy hotfix
    - Reroute traffic
    - Enable maintenance mode
```

### 4. Resolution
```yaml
resolution:
  - Apply permanent fix
  - Verify solution
  - Monitor for recurrence
  - Update documentation
```

### 5. Communication
```yaml
communication:
  internal:
    - Regular status updates
    - Share findings
    - Coordinate response
  
  external:
    - Status page updates
    - Customer notifications
    - Social media updates
```

---

## Postmortem Template

```markdown
# Incident Postmortem

## Incident Summary
**Date**: 2025-01-07  
**Duration**: 2 hours  
**Severity**: P1  
**Status**: Resolved

## Impact
- 5,000 users affected
- 30% of API requests failed
- Revenue impact: $10,000

## Timeline
- 14:00 - Alert triggered
- 14:05 - Team notified
- 14:15 - Root cause identified
- 14:30 - Fix deployed
- 16:00 - Fully resolved

## Root Cause
Database connection pool exhausted due to missing connection timeout configuration.

## What Went Well
- Quick detection via monitoring
- Effective team coordination
- Rollback procedure worked

## What Went Wrong
- No automated circuit breaker
- Missing capacity alerts
- Delayed customer communication

## Action Items
1. [ ] Add connection timeout config
2. [ ] Implement circuit breaker
3. [ ] Add capacity monitoring
4. [ ] Improve incident runbook
5. [ ] Schedule postmortem review

## Lessons Learned
- Need better capacity planning
- Monitoring alerts need tuning
- Communication templates needed
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_MONITORING.md, CLAUDE_DEPLOYMENT.md

