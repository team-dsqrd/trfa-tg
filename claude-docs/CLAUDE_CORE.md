# CLAUDE_CORE.md - Universal Development Principles

## Purpose
This document contains core principles and guidelines applicable across all development domains. Load this file as a foundation for any development task.

---

## Guiding Philosophy

### Core Values
- **Platform Independence**: All recommendations work across cloud providers, on-premises, or hybrid
- **Open Standards**: Emphasis on open-source and standard protocols
- **AI-Augmented Development**: Leverage AI for quality assurance and continuous improvement
- **Design Excellence**: World-class standards for all user-facing systems
- **Continuous Improvement**: Built-in feedback loops and metrics

### Development Mindset
- **User-First**: Prioritize user needs in every decision
- **Quality-Driven**: Code quality is non-negotiable
- **Security-Minded**: Security is not an afterthought
- **Performance-Conscious**: Optimize for speed and efficiency
- **Accessibility-Aware**: Build inclusive systems from the start

---

## Six Pillars of Well-Architected Software

### 1. Operational Excellence

**Principles**:
- Infrastructure as Code (IaC)
- Automated operations
- Continuous monitoring
- Regular review and improvement
- Documentation as code

**Key Practices**:
```yaml
operational_excellence:
  iac:
    tools: [Terraform, Pulumi, Ansible, CloudFormation]
    principles:
      - Version controlled
      - Peer reviewed
      - Automatically tested
      - Self-documenting
  
  observability:
    metrics: [Prometheus, InfluxDB, Graphite]
    logging: [Fluentd, Logstash, ELK Stack]
    tracing: [OpenTelemetry, Jaeger, Zipkin]
  
  automation:
    ci_cd: [GitHub Actions, GitLab CI, Jenkins]
    deployment: [ArgoCD, Flux, Spinnaker]
    testing: [Jest, Cypress, Playwright]
```

### 2. Security

**Zero Trust Architecture**:
- Never trust, always verify
- Assume breach mentality
- Least privilege access
- Defense in depth

**Security Layers**:
```typescript
interface SecurityFramework {
  identity: {
    authentication: ['OAuth 2.0', 'OIDC', 'SAML'];
    authorization: 'Role-Based Access Control (RBAC)';
    mfa: 'Required for all users';
  };
  
  network: {
    encryption: 'TLS 1.3 minimum';
    segmentation: 'Micro-segmentation enabled';
    inspection: 'All traffic inspected';
  };
  
  data: {
    atRest: 'AES-256 encryption';
    inTransit: 'TLS/mTLS';
    classification: ['Public', 'Internal', 'Confidential', 'Restricted'];
  };
  
  application: {
    scanning: ['SAST', 'DAST', 'SCA'];
    secrets: 'Never in code or logs';
    dependencies: 'Regular audits';
  };
}
```

### 3. Reliability

**High Availability Patterns**:
```javascript
// Circuit Breaker Pattern
class CircuitBreaker {
  constructor(options = {}) {
    this.failureThreshold = options.threshold || 5;
    this.timeout = options.timeout || 60000;
    this.state = 'CLOSED';
  }
  
  async execute(fn) {
    if (this.state === 'OPEN') {
      if (this.shouldAttemptReset()) {
        this.state = 'HALF_OPEN';
      } else {
        throw new Error('Circuit breaker is OPEN');
      }
    }
    
    try {
      const result = await fn();
      this.onSuccess();
      return result;
    } catch (error) {
      this.onFailure();
      throw error;
    }
  }
}

// Retry with Exponential Backoff
async function resilientRequest(fn, options = {}) {
  const maxRetries = options.maxRetries || 3;
  const baseDelay = options.baseDelay || 1000;
  const maxDelay = options.maxDelay || 30000;
  
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      return await fn();
    } catch (error) {
      if (attempt === maxRetries - 1) throw error;
      
      const delay = Math.min(
        baseDelay * Math.pow(2, attempt),
        maxDelay
      );
      await new Promise(r => setTimeout(r, delay));
    }
  }
}
```

**Disaster Recovery Strategies**:
```yaml
disaster_recovery:
  strategies:
    active_active:
      rto: "0 minutes"
      rpo: "Near 0"
      cost: "Highest"
    
    active_passive:
      rto: "< 5 minutes"
      rpo: "< 1 minute"
      cost: "High"
    
    pilot_light:
      rto: "< 30 minutes"
      rpo: "< 5 minutes"
      cost: "Moderate"
```

### 4. Performance Efficiency

**Optimization Principles**:
- Right-size resources
- Use caching strategically
- Optimize databases
- Minimize network latency
- Leverage CDNs

**Caching Strategy**:
```typescript
interface CachingLayers {
  browser: {
    storage: ['LocalStorage', 'SessionStorage', 'IndexedDB'];
    serviceWorker: 'Offline-first caching';
  };
  
  cdn: {
    providers: ['CloudFlare', 'Fastly', 'Akamai'];
    strategy: 'Cache-first with stale-while-revalidate';
  };
  
  application: {
    inMemory: ['Redis', 'Memcached'];
    patterns: ['Cache-aside', 'Write-through', 'Write-behind'];
  };
  
  database: {
    queryCache: 'Enabled';
    materialized: 'Pre-computed views';
  };
}
```

### 5. Cost Optimization

**FinOps Principles**:
```yaml
cost_optimization:
  visibility:
    - Real-time cost monitoring
    - Cost allocation by team/project
    - Anomaly detection
  
  optimization:
    compute:
      - Right-sizing based on usage
      - Spot instances for batch workloads
      - Auto-scaling policies
    
    storage:
      - Lifecycle policies
      - Compression and deduplication
      - Tiered storage (hot/warm/cold)
    
    network:
      - CDN for static content
      - Regional optimization
      - Efficient data transfer
  
  governance:
    - Budget alerts
    - Approval workflows
    - Resource tagging enforcement
```

### 6. Sustainability

**Green Computing**:
```typescript
interface SustainabilityPractices {
  measurement: {
    carbonFootprint: 'Track gCO2eq/kWh';
    renewableEnergy: 'Target >75%';
    efficiency: 'Operations per watt';
  };
  
  optimization: {
    scheduling: 'Run batch jobs during renewable peaks';
    architecture: 'ARM processors (40% more efficient)';
    algorithms: 'O(n) over O(n²)';
    frontend: {
      bundleSize: 'Minimize with code splitting';
      images: 'WebP/AVIF formats';
      darkMode: 'Default for OLED';
    };
  };
}
```

---

## Universal Naming Conventions

### File and Directory Structure
```yaml
files:
  components: kebab-case              # user-profile.component.ts
  services: kebab-case.service        # auth.service.ts
  interfaces: PascalCase + I prefix   # IUserProfile.ts
  types: PascalCase + Type suffix     # UserType.ts
  enums: PascalCase singular          # UserRole.ts
  constants: SCREAMING_SNAKE_CASE     # MAX_RETRY_ATTEMPTS.ts
  tests: kebab-case.test/spec         # user-service.test.ts
```

### Database Conventions
```yaml
database:
  tables: snake_case plural           # user_accounts
  columns: snake_case                 # created_at, user_id
  indexes: idx_table_columns          # idx_users_email
  constraints:
    primary: pk_tablename             # pk_users
    foreign: fk_source_target         # fk_orders_users
    unique: uq_table_columns          # uq_users_email
```

### API Endpoints
```yaml
rest:
  pattern: /api/v{version}/{resource}/{id?}
  examples:
    - GET /api/v1/users
    - POST /api/v1/users
    - PUT /api/v1/users/123
    - DELETE /api/v1/users/123

graphql:
  queries: camelCase                  # getUser, listUsers
  mutations: camelCase                # createUser, updateUser
  types: PascalCase                   # User, UserConnection

events:
  pattern: domain.entity.action       # user.profile.updated
  examples:
    - user.created
    - order.placed
    - payment.processed
```

### Infrastructure Resources
```yaml
infrastructure:
  pattern: "{env}-{location}-{app}-{component}-{instance}"
  examples:
    - prod-us-west-api-server-001
    - dev-eu-central-data-bucket-01
    - staging-asia-vpc-subnet-02
```

### Git Conventions
```yaml
branches:
  main: main or master
  feature: feature/description
  bugfix: bugfix/description
  hotfix: hotfix/description
  release: release/version

commits:
  pattern: "type(scope): description"
  types: [feat, fix, docs, style, refactor, test, chore]
  examples:
    - "feat(auth): add OAuth2 support"
    - "fix(api): resolve null pointer in user service"
    - "docs(readme): update installation instructions"
```

---

## Code Quality Standards

### Complexity Metrics
```yaml
quality_gates:
  test_coverage: ≥85%
  code_duplication: <3%
  cyclomatic_complexity: <10
  technical_debt_ratio: <5%
  maintainability_index: ≥65
```

### Code Review Checklist
- [ ] **Functionality**: Code works as intended
- [ ] **Tests**: Adequate test coverage
- [ ] **Security**: No vulnerabilities introduced
- [ ] **Performance**: No obvious bottlenecks
- [ ] **Style**: Follows coding standards
- [ ] **Documentation**: Clear comments and docs
- [ ] **Error Handling**: Proper error management
- [ ] **Dependencies**: Justified and up-to-date

---

## Error Handling Patterns

### Structured Error Handling
```typescript
// Error Classification
enum ErrorSeverity {
  INFO = 'info',
  WARNING = 'warning',
  ERROR = 'error',
  CRITICAL = 'critical'
}

class ApplicationError extends Error {
  constructor(
    message: string,
    public code: string,
    public severity: ErrorSeverity,
    public context?: Record<string, any>
  ) {
    super(message);
    this.name = this.constructor.name;
    Error.captureStackTrace(this, this.constructor);
  }
}

// Graceful Error Handling
async function handleOperation<T>(
  operation: () => Promise<T>,
  fallback?: T
): Promise<T | null> {
  try {
    return await operation();
  } catch (error) {
    logger.error('Operation failed', {
      error: error.message,
      stack: error.stack,
      context: error.context
    });
    
    if (fallback !== undefined) {
      return fallback;
    }
    
    return null;
  }
}
```

---

## Logging Standards

### Structured Logging
```javascript
const logger = {
  levels: ['debug', 'info', 'warn', 'error', 'critical'],
  
  format: {
    timestamp: 'ISO 8601',
    level: 'string',
    message: 'string',
    context: 'object',
    trace_id: 'string',
    span_id: 'string'
  },
  
  best_practices: [
    'Never log sensitive data (passwords, tokens, PII)',
    'Include correlation IDs for request tracing',
    'Log structured data (JSON) not strings',
    'Use appropriate log levels',
    'Include context for debugging'
  ]
};

// Example
logger.info('User login successful', {
  user_id: user.id,
  ip_address: request.ip,
  user_agent: request.headers['user-agent'],
  trace_id: context.traceId
});
```

---

## Documentation Standards

### Code Documentation
```typescript
/**
 * Calculates the total price including tax and discounts
 * 
 * @param items - Array of items with price and quantity
 * @param taxRate - Tax rate as decimal (e.g., 0.08 for 8%)
 * @param discountCode - Optional discount code
 * @returns Total price with tax and discounts applied
 * @throws {ValidationError} If items array is empty
 * @example
 * ```typescript
 * const total = calculateTotal(
 *   [{ price: 10, quantity: 2 }],
 *   0.08,
 *   'SAVE10'
 * );
 * ```
 */
function calculateTotal(
  items: CartItem[],
  taxRate: number,
  discountCode?: string
): number {
  // Implementation
}
```

### API Documentation
```yaml
api_documentation:
  standard: OpenAPI 3.0 / Swagger
  include:
    - Endpoint descriptions
    - Request/response schemas
    - Authentication requirements
    - Example requests
    - Error codes and messages
    - Rate limiting information
```

---

## Testing Philosophy

### Test Pyramid
```
        /\
       /  \      E2E Tests (10%)
      /____\     - User journeys
     /      \    - Critical paths
    /________\   
   /          \  Integration Tests (30%)
  /____________\ - API endpoints
 /              \- Service interactions
/________________\
Unit Tests (60%)
- Business logic
- Utilities
- Components
```

### Testing Principles
1. **Fast**: Unit tests run in milliseconds
2. **Isolated**: Tests don't depend on each other
3. **Repeatable**: Same results every time
4. **Self-validating**: Clear pass/fail
5. **Timely**: Written alongside code

---

## Performance Budgets

### Frontend Metrics
```yaml
performance_targets:
  first_contentful_paint: <1.5s
  time_to_interactive: <3.5s
  cumulative_layout_shift: <0.1
  first_input_delay: <100ms
  largest_contentful_paint: <2.5s
  
  bundle_sizes:
    javascript: <200KB (gzipped)
    css: <50KB (gzipped)
    images: WebP/AVIF, lazy loaded
    fonts: <100KB, preloaded
```

### Backend Metrics
```yaml
api_targets:
  response_time_p50: <100ms
  response_time_p95: <500ms
  response_time_p99: <1000ms
  error_rate: <0.1%
  availability: 99.99%
  throughput: 1000+ req/sec
```

---

## Accessibility Requirements

### WCAG 2.1 AA Compliance
```yaml
accessibility:
  perceivable:
    - Text alternatives for non-text content
    - Captions for audio/video
    - Adaptable layout (responsive)
    - Color contrast ratio ≥4.5:1
  
  operable:
    - Keyboard accessible
    - Sufficient time to read/use
    - No seizure-inducing content
    - Clear navigation
  
  understandable:
    - Readable text
    - Predictable behavior
    - Input assistance
    - Error identification
  
  robust:
    - Valid HTML
    - Compatible with assistive technologies
    - Semantic markup
```

---

## Version Control Best Practices

### Commit Guidelines
```yaml
commits:
  frequency: Small, logical commits
  messages:
    format: "type(scope): description"
    length: "50 chars subject, 72 chars body"
    imperative: "Add feature" not "Added feature"
  
  content:
    atomic: One logical change per commit
    tested: All tests pass
    reviewed: Self-review before push
```

### Branch Strategy
```yaml
branching:
  main: Production-ready code
  develop: Integration branch
  feature/*: New features
  bugfix/*: Bug fixes
  hotfix/*: Critical production fixes
  release/*: Release preparation
```

---

## Success Metrics

### Technical Excellence
```yaml
metrics:
  code_quality:
    test_coverage: ≥85%
    code_duplication: <3%
    complexity: <10
  
  performance:
    page_load: <2s
    api_response: <200ms
    error_rate: <0.1%
  
  security:
    vulnerabilities: 0 critical/high
    patch_time: <24h
  
  reliability:
    uptime: 99.99%
    mttr: <30min
    change_failure: <5%
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Applies To**: All development domains

