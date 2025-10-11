# TheRedFlagApp Bot Monitoring

## Overview

This monitoring setup provides comprehensive observability for TheRedFlagApp Telegram bot, including metrics, logging, health checks, and alerting.

## Components

- **Prometheus**: Metrics collection and storage
- **Grafana**: Visualization and dashboards
- **Loki**: Log aggregation
- **Promtail**: Log collection
- **AlertManager**: Alert routing and notifications
- **Node Exporter**: System metrics
- **Redis Exporter**: Redis metrics
- **Postgres Exporter**: Database metrics

## Quick Start

### 1. Start monitoring stack

```bash
# Start all monitoring services
docker-compose -f docker-compose.monitoring.yml up -d

# Check status
docker-compose -f docker-compose.monitoring.yml ps
```

### 2. Access dashboards

- **Grafana**: http://localhost:3000 (admin/admin)
- **Prometheus**: http://localhost:9090
- **AlertManager**: http://localhost:9093
- **Loki**: http://localhost:3100

### 3. Configure Grafana

1. Login to Grafana
2. Add Prometheus data source (http://prometheus:9090)
3. Add Loki data source (http://loki:3100)
4. Import dashboards from `/monitoring/grafana/dashboards/`

## Bot Health Monitoring

### Using the Debug Command

```bash
# Run full diagnostics
/debug

# Test specific component
/test_component openai
/test_component database
/test_component redis
/test_component face
```

### Health Check Endpoint

The bot exposes a health endpoint when running in webhook mode:

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "health_score": 100,
  "components": {
    "openai": {"status": "healthy", "response_time_ms": 245},
    "database": {"status": "healthy", "response_time_ms": 12},
    "redis": {"status": "healthy", "response_time_ms": 3},
    "face_detection": {"status": "healthy"},
    "telegram": {"status": "healthy"}
  },
  "metrics": {
    "cpu_usage_percent": 15.2,
    "memory_usage_percent": 42.1,
    "disk_usage_percent": 58.3
  }
}
```

## Key Metrics to Monitor

### Application Metrics

- **Image Processing Duration**: Time taken to process each image
- **API Success Rate**: Percentage of successful OpenAI API calls
- **Error Rate**: Overall error rate across all components
- **Rate Limit Hits**: Frequency of rate limiting triggers
- **Active Users**: Number of unique users per day

### System Metrics

- **CPU Usage**: Should stay below 80%
- **Memory Usage**: Should stay below 90%
- **Disk Space**: Alert when below 10%
- **Network I/O**: Monitor for anomalies

### Database Metrics

- **Connection Pool Usage**: Monitor for exhaustion
- **Query Performance**: Slow query detection
- **Storage Growth**: Track database size over time

## Alerts

Configured alerts include:

- **Critical**:
  - Bot down for >2 minutes
  - Database unreachable
  - OpenAI API failures >10%
  - Disk space <10%

- **Warning**:
  - High error rate (>5%)
  - High memory usage (>90%)
  - High CPU usage (>80%)
  - Slow image processing (>10s)

- **Info**:
  - Frequent rate limiting
  - Redis unavailable (optional component)

## Troubleshooting

### Bot Not Processing Images

1. Check health status: `/debug`
2. Review correlation IDs in logs
3. Check specific component: `/test_component openai`
4. Review error messages with correlation IDs

### High Error Rate

1. Check Grafana dashboard for error patterns
2. Review Loki logs for specific errors
3. Check OpenAI API status
4. Verify API keys are valid

### Performance Issues

1. Monitor CPU and memory usage
2. Check database query performance
3. Review image processing duration metrics
4. Check for rate limiting

## Log Analysis

### Finding Errors by Correlation ID

```promql
{job="bot"} |= "correlation_id=abc123"
```

### Viewing All Errors

```promql
{job="bot"} |= "error"
```

### Tracking Specific User

```promql
{job="bot"} |= "user_id=123456789"
```

## Custom Dashboards

Create custom Grafana dashboards for:

1. **User Analytics**: Track user engagement and usage patterns
2. **Risk Analysis**: Monitor risk level distributions
3. **Performance**: Deep dive into processing times
4. **Cost Tracking**: Monitor API usage and costs

## Maintenance

### Log Rotation

Logs are automatically rotated based on:
- Size: Max 100MB per file
- Age: Kept for 30 days
- Compression: Older logs are gzipped

### Metric Retention

- Prometheus: 30 days
- Loki: 7 days
- Grafana: Unlimited (database backed)

### Backup

Regular backups should include:
- Grafana dashboards and configurations
- AlertManager rules
- Prometheus alert rules
- Custom monitoring scripts

## Security Considerations

1. **Access Control**: Secure Grafana with strong passwords
2. **Network Isolation**: Use Docker networks for isolation
3. **Sensitive Data**: Never log API keys or user PII
4. **TLS/SSL**: Enable HTTPS for production deployments
5. **Audit Logs**: Monitor access to monitoring systems

## Integration with External Services

### Slack Notifications

Configure AlertManager to send alerts to Slack:

```yaml
receivers:
  - name: slack
    slack_configs:
      - api_url: 'YOUR_SLACK_WEBHOOK_URL'
        channel: '#alerts'
```

### PagerDuty Integration

For critical alerts, integrate with PagerDuty:

```yaml
receivers:
  - name: pagerduty
    pagerduty_configs:
      - service_key: 'YOUR_PAGERDUTY_KEY'
```

## Support

For issues or questions about monitoring:
1. Check this documentation
2. Review Grafana dashboards for insights
3. Use `/debug` command for diagnostics
4. Check logs with correlation IDs for specific errors