# CLAUDE_DEPLOYMENT.md - Deployment Process

## Purpose
Deployment strategies, release process, and rollback procedures.

**Load with**: `CLAUDE_CORE.md` + `domain/CLAUDE_DEVOPS.md`

---

## Deployment Strategy

### Environments
```yaml
environments:
  development:
    purpose: "Active development"
    deployment: "Automatic on commit"
    data: "Mock data"
  
  staging:
    purpose: "Pre-production testing"
    deployment: "Automatic on merge to develop"
    data: "Anonymized production data"
  
  production:
    purpose: "Live environment"
    deployment: "Manual approval required"
    data: "Real user data"
```

### Deployment Types

#### 1. Blue-Green Deployment
```bash
# Deploy new version (green)
kubectl apply -f k8s/green-deployment.yaml

# Test green environment
./scripts/smoke-tests.sh green

# Switch traffic to green
kubectl patch service app -p '{"spec":{"selector":{"version":"green"}}}'

# Monitor for issues
./scripts/monitor.sh --duration=30m

# If all good, remove blue
# If issues, rollback to blue
kubectl patch service app -p '{"spec":{"selector":{"version":"blue"}}}'
```

#### 2. Canary Deployment
```yaml
# Deploy canary (10% traffic)
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: app
spec:
  hosts:
  - app.example.com
  http:
  - match:
    - headers:
        canary:
          exact: "true"
    route:
    - destination:
        host: app
        subset: v2
  - route:
    - destination:
        host: app
        subset: v1
      weight: 90
    - destination:
        host: app
        subset: v2
      weight: 10
```

### Pre-Deployment Checklist
- [ ] All tests passing
- [ ] Code reviewed and approved
- [ ] Staging environment tested
- [ ] Database migrations ready
- [ ] Rollback plan documented
- [ ] Monitoring alerts configured
- [ ] Stakeholders notified

### Post-Deployment Checklist
- [ ] Smoke tests pass
- [ ] Monitoring dashboards normal
- [ ] Error rates acceptable
- [ ] Performance metrics good
- [ ] Users can access system
- [ ] Team notified of deployment

---

## Rollback Procedures

### Quick Rollback
```bash
# Kubernetes rollback
kubectl rollout undo deployment/app

# Verify
kubectl rollout status deployment/app
```

### Database Rollback
```bash
# Run down migration
npm run migrate:down

# Verify schema
npm run db:verify
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_DEVOPS.md, CLAUDE_INCIDENT.md

