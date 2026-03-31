# Production Operations Guide

**For:** DevOps Engineers, Cloud Architects, Operations Teams  
**Version:** 1.0  
**Last Updated:** 2026-03-31

## Table of Contents

1. [Deployment](#deployment)
2. [Monitoring & Alerting](#monitoring--alerting)
3. [Incident Response](#incident-response)
4. [Capacity Planning](#capacity-planning)
5. [Maintenance](#maintenance)
6. [Disaster Recovery](#disaster-recovery)
7. [Security Operations](#security-operations)
8. [Troubleshooting](#troubleshooting)

## Deployment

### Prerequisites

- Docker 24.0+
- Docker Compose 2.20+
- Kubernetes 1.25+ (optional, for HA setup)
- PostgreSQL 14+ (external or managed)
- Redis 7+ (external or managed)
- Authentik 2024.1+ (external deployment)
- NetBird 1.17+ (external deployment)
- Proxmox 8+ (optional, for VM labs)

### Production Checklist

```bash
# Pre-deployment validation
✓ SSL/TLS certificates obtained
✓ DNS records created
✓ Database backups configured
✓ Redis replication enabled
✓ External auth endpoints accessible
✓ NetBird API credentials secured
✓ Proxmox API credentials secured
✓ Monitoring stack deployed
✓ Log aggregation configured
✓ Firewall rules implemented
✓ Load balancer configured
✓ Disaster recovery plan tested
```

### Docker Compose Production

```yaml
# Production docker-compose override
version: '3.8'

services:
  api:
    image: cyber-range-api:1.0.0
    environment:
      APP_ENV: production
      LOG_LEVEL: info
      WORKERS: 4
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  postgres:
    image: postgres:14-alpine
    environment:
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    backup:
      schedule: "0 2 * * *"  # Daily at 2 AM
      retention: 30  # days
```

### Kubernetes Deployment

```yaml
# Example Kubernetes manifests

apiVersion: v1
kind: Namespace
metadata:
  name: cyber-range

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: cyber-range
spec:
  replicas: 3
  selector:
    matchLabels:
      app: api
  template:
    metadata:
      labels:
        app: api
    spec:
      containers:
      - name: api
        image: cyber-range-api:1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-creds
              key: url
        resources:
          limits:
            cpu: "2"
            memory: "2Gi"
          requests:
            cpu: "500m"
            memory: "512Mi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 40
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /readiness
            port: 8000
          initialDelaySeconds: 20
          periodSeconds: 5

---
apiVersion: autoscaling.k8s.io/v2
kind: HorizontalPodAutoscaler
metadata:
  name: api-hpa
  namespace: cyber-range
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: api
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

## Monitoring & Alerting

### Prometheus Configuration

```yaml
# infra/docker/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: 'cyber-range-production'

alerting:
  alertmanagers:
    - static_configs:
      - targets: ['alertmanager:9093']

rule_files:
  - '/etc/prometheus/rules/*.yml'

scrape_configs:
  - job_name: 'api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'
    scrape_interval: 10s
    scrape_timeout: 5s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']

  - job_name: 'netbird'
    static_configs:
      - targets: ['netbird.example.com:9100']
```

### Alert Rules

```yaml
# infra/docker/prometheus-rules.yml
groups:
- name: cyber-range
  interval: 30s
  rules:

  # API Health Alerts
  - alert: APIDown
    expr: up{job="api"} == 0
    for: 2m
    annotations:
      summary: "API is down"

  - alert: HighAPILatency
    expr: histogram_quantile(0.99, http_request_duration_seconds) > 0.5
    for: 5m
    annotations:
      summary: "API P99 latency > 500ms"

  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
    for: 5m
    annotations:
      summary: "API error rate > 5%"

  # Database Alerts
  - alert: DatabaseDown
    expr: up{job="postgres"} == 0
    for: 1m
    annotations:
      summary: "PostgreSQL is down"

  - alert: DatabaseConnectivity
    expr: pg_stat_activity_count > 95
    for: 5m
    annotations:
      summary: "Database near max connections"

  # Lab Lifecycle Alerts
  - alert: HighLabFailureRate
    expr: rate(labs_destroyed_total[5m]) / rate(labs_launched_total[5m]) > 0.1
    for: 10m
    annotations:
      summary: "Lab failure rate > 10%"

  - alert: LongLabLaunchTime
    expr: histogram_quantile(0.95, lab_launch_duration_seconds) > 120
    for: 10m
    annotations:
      summary: "Lab launch P95 > 2 minutes"

  # Authentication Alerts
  - alert: HighLoginFailureRate
    expr: rate(user_logins_total{success="false"}[5m]) / rate(user_logins_total[5m]) > 0.2
    for: 5m
    annotations:
      summary: "Login failure rate > 20%"

  # NetBird Sync Alerts
  - alert: NetBirdSyncFailing
    expr: rate(netbird_sync_total{status="failure"}[5m]) > 0.5
    for: 10m
    annotations:
      summary: "NetBird sync failing"

  # Resource Alerts
  - alert: HighMemoryUsage
    expr: container_memory_usage_bytes / container_spec_memory_limit_bytes > 0.85
    for: 5m
    annotations:
      summary: "Container memory > 85%"

  - alert: HighDiskUsage
    expr: (node_filesystem_avail_bytes / node_filesystem_size_bytes) < 0.1
    for: 10m
    annotations:
      summary: "Disk usage > 90%"
```

### Grafana Dashboards

Key dashboards to create:

1. **Overview Dashboard**
   - System health status
   - Active labs count
   - API error rate
   - Database connections

2. **Lab Operations Dashboard**
   - Lab launch rate
   - Lab reset rate
   - Lab destroy rate
   - Lab success rate by scenario

3. **Performance Dashboard**
   - API latency (P50, P95, P99)
   - Database query times
   - Worker job queue depth
   - Memory usage trends

4. **Security Dashboard**
   - Login attempts and failures
   - CSRF token validation
   - Rate limit hits
   - Audit events

5. **NetBird Dashboard**
   - Peer count
   - Group membership changes
   - Policy updates
   - Network latency

## Incident Response

### Incident Severity Levels

| Level | Description | Response Time | Example |
|-------|-------------|---|---|
| **Critical** | Service unavailable, data loss risk | 15 min | Database down, API completely offline |
| **High** | Major functionality impaired | 30 min | Lab provisioning failing, Auth broken |
| **Medium** | Minor functionality impaired | 2 hours | Slow API response, Hints not loading |
| **Low** | Non-critical issue | 24 hours | Cosmetic UI bugs, Low error logs |

### Incident Playbooks

#### API Crash

```bash
# 1. Assess
curl http://localhost:8000/health
docker ps | grep api

# 2. Check logs
docker logs -f cyber-range_api_1

# 3. Resource check
docker stats

# 4. Restart
docker restart cyber-range_api_1

# 5. Verify
curl http://localhost:8000/health
# Monitor metrics for 5 minutes

# 6. Post-mortem
# Review logs for root cause
# Check for out-of-memory, uncaught exceptions, etc.
```

#### Database Connection Pool Issues

```bash
# 1. Check connections
docker exec cyber-range_postgres psql -U cyber_range -d cyber_range \
  -c "SELECT count(*) FROM pg_stat_activity;"

# 2. View active connections
docker exec cyber-range_postgres psql -U cyber_range -d cyber_range \
  -c "SELECT pid, usename, state FROM pg_stat_activity;"

# 3. Kill long-running queries (if needed)
docker exec cyber-range_postgres psql -U cyber_range -d cyber_range \
  -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'active';"

# 4. Restart connection pool
docker restart cyber-range_api_1
```

#### High Memory Usage

```bash
# 1. Identify culprit
docker stats --no-stream

# 2. Check for memory leaks
# Review recent code changes
# Check for infinite loops or unbounded collections

# 3. Increase resource limits
# Update docker-compose.yml resource limits
# Redeploy

# 4. Monitor
docker stats cyber-range_api_1
```

#### NetBird Sync Failure

```bash
# 1. Check API connectivity
curl -H "Authorization: Bearer $NETBIRD_TOKEN" \
  https://netbird.example.com/api/groups

# 2. Check recent changes
# Review NETBIRD_API_URL and credentials

# 3. Retry sync
docker exec cyber-range_api_1 \
  curl -X POST http://localhost:8000/api/v1/admin/netbird/sync

# 4. Check Authentik groups
# Verify role mapping environment variables
```

## Capacity Planning

### Scaling Estimates

| Metric | 100 Labs | 500 Labs | 1000 Labs |
|--------|----------|----------|-----------|
| API CPU | 2 cores | 4 cores | 8 cores |
| API Memory | 2 GB | 4 GB | 8 GB |
| DB CPU | 2 cores | 4 cores | 8 cores |
| DB Memory | 4 GB | 8 GB | 16 GB |
| Storage (per lab) | 1-10 GB | 1-10 GB | 1-10 GB |
| Network | 100 Mbps | 500 Mbps | 1 Gbps |

### Bottleneck Analysis

```
Lab Provisioning Bottleneck:
- Proxmox clone time: avg 30s per VM
- Network attachment: avg 5s
- Config application: avg 10s
- Total: ~45s minimum per lab

→ Mitigation: Use template caching, parallel provisioning

Database Bottleneck:
- Connection pool size: 20 by default
- At 1000 labs with 0.5% active queries = ~5 connections
- At peak (100% active) = ~1000 connections → pool exhaustion

→ Mitigation: Scale connection pool, add read replicas

Network Bottleneck:
- Lab network isolation via NetBird overlay
- Each lab peer needs bandwidth  for learning traffic
- 1000 labs × 100 Mbps = 100 Gbps aggregate

→ Mitigation: QoS policies, regional distribution
```

## Maintenance

### Regular Tasks

```bash
# Daily
- Review error logs for anomalies
- Check disk space utilization
- Verify backup completion

# Weekly
- Review performance trends
- Check for security updates
- Validate disaster recovery procedure

# Monthly
- Rotate credentials (API keys, database passwords)
- Review audit logs
- Test backup restoration
- Run penetration testing

# Quarterly
- Update dependencies
- Review security policies
- Capacity planning review
- Customer feedback review
```

### Backup Strategy

```bash
# Database backup
docker exec postgres pg_dump -U cyber_range cyber_range | \
  gzip > backups/cyber_range_$(date +%Y%m%d_%H%M%S).sql.gz

# Retention: 30 days of daily, 12 months of monthly
# Verify: Monthly restore test to separate DB

# Configuration backup
tar -czf backups/config_$(date +%Y%m%d).tar.gz \
  .env docker-compose.yml infra/

# Scenario files backup
tar -czf backups/scenarios_$(date +%Y%m%d).tar.gz \
  scenarios/
```

### Upgrades

```bash
# Prerequisite: Backup everything
./dev.sh backup

# Test in staging first
git pull
docker-compose build
docker-compose up -d

# Verify
curl http://localhost:8000/health
docker-compose logs -f

# Run migrations
docker-compose exec api alembic upgrade head

# Validate
pytest

# If rollback needed
git checkout previous-tag
docker-compose down && docker-compose up -d
```

## Disaster Recovery

### RTO/RPO Targets

| Scenario | RTO | RPO | Strategy |
|----------|-----|-----|----------|
| Single service down | 5 min | 0 | Auto-restart, health checks |
| Database corruption | 30 min | 1 hour | Restore from backup |
| Full cluster loss | 2 hours | 1 hour | Rebuild from backup, multi-region |
| Region unavailable | 4 hours | 1 hour | Failover to secondary region |

### Backup & Restore Procedure

```bash
# Backup
BACKUP_DIR=/external/storage/cyber-range/$(date +%Y%m%d)
mkdir -p $BACKUP_DIR

# Database
pg_dump postgresql://user:pass@postgres:5432/cyber_range | \
  gzip > $BACKUP_DIR/database.sql.gz

# Redis
docker exec redis redis-cli --rdb /data/dump.rdb
cp /var/lib/redis/dump.rdb $BACKUP_DIR/

# Application data
tar -czf $BACKUP_DIR/app.tar.gz apps/ scenarios/ infra/

# Verify backup
file $BACKUP_DIR/database.sql.gz  # Should be gzip
gunzip -t $BACKUP_DIR/database.sql.gz

# Restore (when needed)
gunzip < backups/database.sql.gz | \
  psql postgresql://user:pass@postgres:5432/cyber_range
```

## Security Operations

### Vulnerability Scanning

```bash
# Container image scanning
trivy image cyber-range-api:latest

# Dependency scanning
pip install safety
safety check

# Code scanning
bandit -r apps/ packages/

# Configuration review
checkov -d .
```

### Log Analysis (ELK Stack)

```bash
# Index all audit events
# Elasticsearch mapping
{
  "mappings": {
    "properties": {
      "event_type": { "type": "keyword" },
      "actor_role": { "type": "keyword" },
      "target_type": { "type": "keyword" },
      "timestamp": { "type": "date" },
      "metadata": { "type": "object", "enabled": true }
    }
  }
}

# Kibana queries for investigation
event_type:lab_* AND status:failure
actor_role:admin AND event_type:*
target_type:"user" AND NOT source_ip:<internal>
```

## Troubleshooting

### Common Issues

#### "Database connection failed"
```
Solution: 
1. Check POSTGRES_* environment variables
2. Verify PostgreSQL container is running: docker ps | grep postgres
3. Test connection: docker exec api psql $DATABASE_URL -c "\dt"
4. Check firewall rules for port 5432
```

#### "Lab provisioning timeout"
```
Solution:
1. Check Proxmox API availability
2. Verify credentials in settings
3. Check Proxmox node capacity (CPU, memory, disk)
4. Review Proxmox task logs for errors
5. Increase provisioning timeout in settings
```

#### "NetBird sync failing"
```
Solution:
1. Verify NETBIRD_API_URL and NETBIRD_TOKEN
2. Check NetBird API health
3. Verify network connectivity to NetBird
4. Review role mapping configuration
5. Check NetBird group existence
```

#### "High memory usage"
```
Solution:
1. Identify consumer: docker stats
2. Check for connection leaks: ps aux | grep -i python
3. Monitor GC: docker logs --tail=100 api | grep garbage
4. Scale horizontally: increase replicas
5. Implement circuit breaker for external calls
```

### Debugging Tools

```bash
# API logs with filter
docker logs cyber-range_api_1 | grep ERROR

# Database queries
docker exec postgres psql -U cyber_range cyber_range \
  -c "SELECT query, calls, mean_time FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;"

# Network connectivity
docker exec api curl -v https://netbird.example.com/api/health

# Performance profiling
docker exec api python -m cProfile -o app.prof -m uvicorn src.main:app

# Memory profiling
pip install memory-profiler
python -m memory_profiler app.py
```

---

**Last Updated:** 2026-03-31  
**Maintained By:** DevOps Team  
**Questions?** Contact: ops@example.com
