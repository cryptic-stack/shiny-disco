# Deployment Runbook

This guide covers deploying Cyber Range Portal to production.

## Pre-Deployment Checklist

- [ ] All tests passing
- [ ] Environment variables set securely
- [ ] HTTPS certificates provisioned
- [ ] PostgreSQL database set up with backups
- [ ] Redis cluster or service ready
- [ ] Authentik instance configured
- [ ] NetBird instance configured
- [ ] Domain name configured with DNS
- [ ] Load balancer / reverse proxy configured
- [ ] Monitoring and alerting set up
- [ ] Backup and recovery procedures documented

## Environment Variables

Set these securely (never hardcoded in code):

```bash
# Use AWS Secrets Manager, HashiCorp Vault, or other secret management
export APP_ENV=production
export APP_URL=https://your-domain.com
export API_URL=https://your-domain.com

# Database (use managed service like AWS RDS)
export POSTGRES_HOST=prod-db.xxxx.rds.amazonaws.com
export POSTGRES_USER=dbuser
export POSTGRES_PASSWORD=${DB_PASSWORD}

# Redis (use managed service like AWS ElastiCache)
export REDIS_URL=redis://prod-redis.cache.amazonaws.com:6379/0

# OIDC / Authentik
export OIDC_ISSUER_URL=https://auth.your-domain.com/application/o/cyber-range/
export OIDC_CLIENT_ID=${OIDC_CLIENT_ID}
export OIDC_CLIENT_SECRET=${OIDC_CLIENT_SECRET}

# NetBird
export NETBIRD_API_URL=https://netbird.your-domain.com/api
export NETBIRD_TOKEN=${NETBIRD_TOKEN}

# Session security
export SESSION_SECRET=${RANDOM_SECURE_SECRET}
export SESSION_COOKIE_SECURE=true
export SESSION_COOKIE_HTTPONLY=true
```

## Kubernetes Deployment (Example)

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cyber-range-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: cyber-range-api
  template:
    metadata:
      labels:
        app: cyber-range-api
    spec:
      containers:
      - name: api
        image: your-registry.azurecr.io/cyber-range-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: APP_ENV
          value: "production"
        - name: POSTGRES_HOST
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: host
        # ... other env vars
        resources:
          requests:
            cpu: "500m"
            memory: "512Mi"
          limits:
            cpu: "1000m"
            memory: "1Gi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
      - name: worker
        image: your-registry.azurecr.io/cyber-range-worker:latest
        # ... similar configuration
```

## Docker Compose Deployment (VPS)

```bash
# SSH into VPS
ssh user@your-server.com

# Clone repository
git clone https://github.com/cryptic-stack/shiny-disco.git cyber-range-portal
cd cyber-range-portal

# Set up environment
cp .env.example .env
# Edit .env with production values

# Create directories for persistent volumes
mkdir -p /var/lib/cyber-range/{postgres,redis,caddy}

# Start services (with manual image pulls)
docker pull postgres:15-alpine
docker pull redis:7-alpine
docker pull caddy:2-alpine

# Build and start
docker compose build
docker compose up -d

# Initialize database
docker compose exec api alembic upgrade head
docker compose exec api python -m src.cli.seed_data

# Verify health
curl https://your-domain.com/health
```

## CI/CD Pipeline (GitHub Actions)

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    
    - name: Build Docker Images
      run: docker compose build
    
    - name: Run Tests
      run: docker compose run api pytest
    
    - name: Push to Registry
      env:
        DOCKER_REGISTRY: ${{ secrets.DOCKER_REGISTRY }}
        DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
        DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
      run: |
        echo $DOCKER_PASSWORD | docker login -u $DOCKER_USERNAME --password-stdin $DOCKER_REGISTRY
        docker tag cyber-range-api:latest $DOCKER_REGISTRY/cyber-range-api:latest
        docker push $DOCKER_REGISTRY/cyber-range-api:latest
    
    - name: Deploy to Kubernetes
      run: |
        kubectl apply -f k8s/
        kubectl rollout status deployment/cyber-range-api
```

## Monitoring and Logging

### Application Monitoring

```bash
# Health check endpoint
curl https://your-domain.com/health

# Response should be:
{
  "status": "healthy",
  "version": "0.1.0",
  "environment": "production"
}
```

### Database Backups

```bash
# Automated daily backup (cron job)
0 2 * * * /usr/local/bin/backup-postgres.sh

# Manual backup
docker compose exec postgres pg_dump -U cyber_range cyber_range > backup.sql

# Restore from backup
docker compose exec postgres psql -U cyber_range cyber_range < backup.sql
```

### Log Aggregation

Use CloudWatch, ELK Stack, or similar:

```bash
# Container logs
docker compose logs --follow api worker

# Structured logging in application (already implemented)
# All logs go to stdout in JSON format for easy parsing
```

## Security Hardening

1. **Network Security**
   - Only expose HTTPS (port 443)
   - Use security groups / firewalls
   - Rate limiting on API endpoints

2. **Application Security**
   - Keep dependencies updated
   - Regular security scanning
   - CORS properly configured
   - CSRF protection on session endpoints

3. **Infrastructure Security**
   - Encrypted database connections
   - Secrets management (not in code/git)
   - SSH key-based access only
   - Regular security patches

4. **Audit & Compliance**
   - All actions logged to audit table
   - Logs retained for compliance period
   - Regular audit log reviews

## Disaster Recovery

### Database Recovery

```bash
# Keep backups in separate cloud storage
aws s3 cp backup.sql s3://my-backups/cyber-range/$(date +%Y%m%d).sql

# Restore process
aws s3 cp s3://my-backups/cyber-range/YYYYMMDD.sql .
docker compose exec postgres psql -U cyber_range cyber_range < YYYYMMDD.sql
```

## Rollback Procedures

```bash
# If new version has issues, rollback to previous image:
docker compose down
docker pull your-registry.azurecr.io/cyber-range-api:v1.2.3
docker tag your-registry.azurecr.io/cyber-range-api:v1.2.3 cyber-range-api:latest
docker compose up -d
```

## Scaling

### Horizontal Scaling

- API server: Stateless, can add multiple replicas behind load balancer
- Worker: Stateless, can add multiple replicas
- Database: Use connection pooling, consider read replicas
- Redis: Use cluster mode or sentinel for HA

### Performance Tuning

```python
# Database connection pooling (in src/db/database.py)
engine = create_async_engine(
    DATABASE_URL,
    pool_size=50,  # Increase for production
    max_overflow=100,
    pool_pre_ping=True,
)
```

## Support and Updates

- Monitor security bulletins for dependencies
- Plan regular update cycles
- Test updates in staging first
- Keep database backups before major updates
