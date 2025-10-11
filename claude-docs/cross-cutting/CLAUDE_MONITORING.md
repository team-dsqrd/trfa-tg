# CLAUDE_MONITORING.md - Observability & Monitoring

## Purpose
Comprehensive monitoring, logging, and observability practices for production systems.

**Load with**: `CLAUDE_CORE.md` + `domain/CLAUDE_DEVOPS.md`

---

## Observability Pillars

### Metrics, Logs, Traces

```yaml
observability:
  metrics:
    tools: [Prometheus, InfluxDB, Graphite]
    types:
      - Counter: "Monotonically increasing values"
      - Gauge: "Current value that can go up/down"
      - Histogram: "Distribution of values"
      - Summary: "Similar to histogram with quantiles"
  
  logs:
    tools: [ELK Stack, Loki, Splunk]
    levels: [DEBUG, INFO, WARN, ERROR, FATAL]
    structured: true  # JSON format
  
  traces:
    standard: OpenTelemetry
    tools: [Jaeger, Zipkin, Tempo]
    sampling: "Adaptive based on error rate"
```

---

## Application Metrics

### Prometheus Metrics (Node.js)

```typescript
import promClient from 'prom-client';

// Create registry
const register = new promClient.Registry();

// Default metrics (CPU, memory, etc.)
promClient.collectDefaultMetrics({ register });

// Custom metrics
const httpRequestDuration = new promClient.Histogram({
  name: 'http_request_duration_seconds',
  help: 'Duration of HTTP requests in seconds',
  labelNames: ['method', 'route', 'status_code'],
  buckets: [0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1, 2, 5]
});

const httpRequestTotal = new promClient.Counter({
  name: 'http_requests_total',
  help: 'Total number of HTTP requests',
  labelNames: ['method', 'route', 'status_code']
});

const activeConnections = new promClient.Gauge({
  name: 'active_connections',
  help: 'Number of active connections'
});

const databaseQueryDuration = new promClient.Histogram({
  name: 'database_query_duration_seconds',
  help: 'Duration of database queries',
  labelNames: ['operation', 'table'],
  buckets: [0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1]
});

register.registerMetric(httpRequestDuration);
register.registerMetric(httpRequestTotal);
register.registerMetric(activeConnections);
register.registerMetric(databaseQueryDuration);

// Middleware to track metrics
app.use((req, res, next) => {
  const start = Date.now();
  activeConnections.inc();
  
  res.on('finish', () => {
    const duration = (Date.now() - start) / 1000;
    const route = req.route?.path || req.path;
    
    httpRequestDuration
      .labels(req.method, route, res.statusCode.toString())
      .observe(duration);
    
    httpRequestTotal
      .labels(req.method, route, res.statusCode.toString())
      .inc();
    
    activeConnections.dec();
  });
  
  next();
});

// Metrics endpoint
app.get('/metrics', async (req, res) => {
  res.set('Content-Type', register.contentType);
  res.end(await register.metrics());
});
```

### Business Metrics

```typescript
class BusinessMetrics {
  private signupsCounter: promClient.Counter;
  private orderValueHistogram: promClient.Histogram;
  private activeUsersGauge: promClient.Gauge;
  
  constructor(register: promClient.Registry) {
    this.signupsCounter = new promClient.Counter({
      name: 'user_signups_total',
      help: 'Total number of user signups',
      labelNames: ['source', 'plan']
    });
    
    this.orderValueHistogram = new promClient.Histogram({
      name: 'order_value_dollars',
      help: 'Distribution of order values',
      buckets: [10, 50, 100, 250, 500, 1000, 5000]
    });
    
    this.activeUsersGauge = new promClient.Gauge({
      name: 'active_users',
      help: 'Number of currently active users'
    });
    
    register.registerMetric(this.signupsCounter);
    register.registerMetric(this.orderValueHistogram);
    register.registerMetric(this.activeUsersGauge);
  }
  
  trackSignup(source: string, plan: string): void {
    this.signupsCounter.labels(source, plan).inc();
  }
  
  trackOrder(value: number): void {
    this.orderValueHistogram.observe(value);
  }
  
  setActiveUsers(count: number): void {
    this.activeUsersGauge.set(count);
  }
}
```

---

## Structured Logging

### Logger Implementation

```typescript
import winston from 'winston';

// Create logger
const logger = winston.createLogger({
  level: process.env.LOG_LEVEL || 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.errors({ stack: true }),
    winston.format.json()
  ),
  defaultMeta: {
    service: process.env.SERVICE_NAME,
    environment: process.env.NODE_ENV,
    version: process.env.APP_VERSION
  },
  transports: [
    // Console output
    new winston.transports.Console({
      format: winston.format.combine(
        winston.format.colorize(),
        winston.format.simple()
      )
    }),
    
    // File output
    new winston.transports.File({
      filename: 'logs/error.log',
      level: 'error'
    }),
    new winston.transports.File({
      filename: 'logs/combined.log'
    })
  ]
});

// Add request ID to all logs
app.use((req, res, next) => {
  req.id = crypto.randomUUID();
  req.log = logger.child({ requestId: req.id });
  next();
});

// Usage examples
app.get('/api/users/:id', async (req, res) => {
  req.log.info('Fetching user', { userId: req.params.id });
  
  try {
    const user = await userService.getUser(req.params.id);
    
    req.log.info('User fetched successfully', {
      userId: user.id,
      duration: Date.now() - req.startTime
    });
    
    res.json(user);
  } catch (error) {
    req.log.error('Failed to fetch user', {
      userId: req.params.id,
      error: error.message,
      stack: error.stack
    });
    
    res.status(500).json({ error: 'Internal server error' });
  }
});

// Log levels and when to use them
/*
DEBUG: Detailed information for debugging
logger.debug('Processing item', { itemId, step: 'validation' });

INFO: General informational messages
logger.info('User logged in', { userId });

WARN: Warning messages
logger.warn('High memory usage', { usage: '85%' });

ERROR: Error messages
logger.error('Database connection failed', { error });

FATAL: Critical errors
logger.fatal('System shutting down', { reason });
*/
```

---

## Distributed Tracing

### OpenTelemetry Setup

```typescript
import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { JaegerExporter } from '@opentelemetry/exporter-jaeger';

// Configure SDK
const sdk = new NodeSDK({
  serviceName: 'my-service',
  traceExporter: new JaegerExporter({
    endpoint: 'http://jaeger:14268/api/traces'
  }),
  instrumentations: [
    getNodeAutoInstrumentations({
      '@opentelemetry/instrumentation-http': {
        enabled: true
      },
      '@opentelemetry/instrumentation-express': {
        enabled: true
      },
      '@opentelemetry/instrumentation-pg': {
        enabled: true
      },
      '@opentelemetry/instrumentation-redis': {
        enabled: true
      }
    })
  ]
});

// Start SDK
sdk.start();

// Custom spans
import { trace } from '@opentelemetry/api';

const tracer = trace.getTracer('my-service');

async function processOrder(orderId: string) {
  const span = tracer.startSpan('processOrder');
  span.setAttribute('orderId', orderId);
  
  try {
    // Add events to span
    span.addEvent('Validating order');
    await validateOrder(orderId);
    
    span.addEvent('Processing payment');
    await processPayment(orderId);
    
    span.addEvent('Updating inventory');
    await updateInventory(orderId);
    
    span.setStatus({ code: 0 }); // Success
  } catch (error) {
    span.recordException(error);
    span.setStatus({ code: 2, message: error.message }); // Error
    throw error;
  } finally {
    span.end();
  }
}
```

---

## Alerting

### Alert Rules (Prometheus)

```yaml
# alerts.yml
groups:
  - name: application
    interval: 30s
    rules:
      # High error rate
      - alert: HighErrorRate
        expr: |
          rate(http_requests_total{status_code=~"5.."}[5m])
          /
          rate(http_requests_total[5m])
          > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }} on {{ $labels.instance }}"
      
      # High latency
      - alert: HighLatency
        expr: |
          histogram_quantile(0.95,
            rate(http_request_duration_seconds_bucket[5m])
          ) > 1
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High response time"
          description: "P95 latency is {{ $value }}s on {{ $labels.instance }}"
      
      # Low disk space
      - alert: LowDiskSpace
        expr: |
          (node_filesystem_avail_bytes{mountpoint="/"} 
          / 
          node_filesystem_size_bytes{mountpoint="/"}) * 100 < 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Low disk space"
          description: "Only {{ $value | humanize }}% disk space remaining"
      
      # Database connection issues
      - alert: DatabaseConnectionPoolExhausted
        expr: database_pool_active_connections >= database_pool_max_connections
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Database connection pool exhausted"
          description: "All database connections are in use"
```

### Alert Manager Configuration

```yaml
# alertmanager.yml
global:
  resolve_timeout: 5m
  
route:
  group_by: ['alertname', 'cluster']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'team-notifications'
  
  routes:
    - match:
        severity: critical
      receiver: 'pagerduty'
      continue: true
    
    - match:
        severity: warning
      receiver: 'slack-warnings'
    
    - match:
        severity: info
      receiver: 'email'

receivers:
  - name: 'pagerduty'
    pagerduty_configs:
      - service_key: '<pagerduty-key>'
        description: '{{ .CommonAnnotations.summary }}'
  
  - name: 'slack-warnings'
    slack_configs:
      - api_url: '<slack-webhook-url>'
        channel: '#alerts'
        title: '{{ .CommonAnnotations.summary }}'
        text: '{{ .CommonAnnotations.description }}'
  
  - name: 'email'
    email_configs:
      - to: 'team@example.com'
        from: 'alerts@example.com'
        smarthost: 'smtp.example.com:587'
  
  - name: 'team-notifications'
    slack_configs:
      - api_url: '<slack-webhook-url>'
        channel: '#monitoring'

inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'instance']
```

---

## Dashboards

### Grafana Dashboard (JSON)

```json
{
  "dashboard": {
    "title": "Application Metrics",
    "panels": [
      {
        "title": "Request Rate",
        "targets": [{
          "expr": "rate(http_requests_total[5m])"
        }],
        "type": "graph"
      },
      {
        "title": "Error Rate",
        "targets": [{
          "expr": "rate(http_requests_total{status_code=~'5..'}[5m])"
        }],
        "type": "graph",
        "alert": {
          "conditions": [{
            "evaluator": {
              "params": [0.05],
              "type": "gt"
            }
          }]
        }
      },
      {
        "title": "Response Time (P95)",
        "targets": [{
          "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))"
        }],
        "type": "graph"
      },
      {
        "title": "Active Users",
        "targets": [{
          "expr": "active_users"
        }],
        "type": "stat"
      }
    ]
  }
}
```

---

## Health Checks

### Comprehensive Health Endpoint

```typescript
interface HealthCheck {
  name: string;
  status: 'healthy' | 'degraded' | 'unhealthy';
  message?: string;
  responseTime?: number;
}

class HealthCheckService {
  async checkDatabase(): Promise<HealthCheck> {
    const start = Date.now();
    
    try {
      await db.query('SELECT 1');
      return {
        name: 'database',
        status: 'healthy',
        responseTime: Date.now() - start
      };
    } catch (error) {
      return {
        name: 'database',
        status: 'unhealthy',
        message: error.message,
        responseTime: Date.now() - start
      };
    }
  }
  
  async checkRedis(): Promise<HealthCheck> {
    const start = Date.now();
    
    try {
      await redis.ping();
      return {
        name: 'redis',
        status: 'healthy',
        responseTime: Date.now() - start
      };
    } catch (error) {
      return {
        name: 'redis',
        status: 'unhealthy',
        message: error.message,
        responseTime: Date.now() - start
      };
    }
  }
  
  async checkExternalAPI(): Promise<HealthCheck> {
    const start = Date.now();
    
    try {
      const response = await fetch('https://api.external.com/health', {
        timeout: 5000
      });
      
      if (!response.ok) {
        return {
          name: 'external-api',
          status: 'degraded',
          message: 'API returned non-200 status',
          responseTime: Date.now() - start
        };
      }
      
      return {
        name: 'external-api',
        status: 'healthy',
        responseTime: Date.now() - start
      };
    } catch (error) {
      return {
        name: 'external-api',
        status: 'unhealthy',
        message: error.message,
        responseTime: Date.now() - start
      };
    }
  }
  
  async checkOverall(): Promise<{
    status: string;
    checks: HealthCheck[];
    timestamp: string;
  }> {
    const checks = await Promise.all([
      this.checkDatabase(),
      this.checkRedis(),
      this.checkExternalAPI()
    ]);
    
    const hasUnhealthy = checks.some(c => c.status === 'unhealthy');
    const hasDegraded = checks.some(c => c.status === 'degraded');
    
    let overallStatus = 'healthy';
    if (hasUnhealthy) overallStatus = 'unhealthy';
    else if (hasDegraded) overallStatus = 'degraded';
    
    return {
      status: overallStatus,
      checks,
      timestamp: new Date().toISOString()
    };
  }
}

// Endpoints
app.get('/health/live', (req, res) => {
  // Liveness probe - is the app running?
  res.status(200).json({ status: 'ok' });
});

app.get('/health/ready', async (req, res) => {
  // Readiness probe - is the app ready to serve traffic?
  const health = await healthCheckService.checkOverall();
  
  if (health.status === 'unhealthy') {
    res.status(503).json(health);
  } else {
    res.status(200).json(health);
  }
});
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_DEVOPS.md, CLAUDE_BACKEND.md

