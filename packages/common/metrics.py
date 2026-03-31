"""
Prometheus metrics for cyber range portal.

Provides instrumentation for:
- API request latency and counts
- Lab lifecycle events
- Authentication events
- Database operations
- Job queue metrics
"""

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry
from enum import Enum

# Create registry
registry = CollectorRegistry()

# ============================================================================
# API Metrics
# ============================================================================

http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
    registry=registry,
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    registry=registry,
)

# ============================================================================
# Lab Lifecycle Metrics
# ============================================================================

labs_launched_total = Counter(
    "labs_launched_total",
    "Total labs launched",
    ["scenario", "provisioner"],
    registry=registry,
)

labs_active = Gauge(
    "labs_active",
    "Currently active labs",
    ["scenario"],
    registry=registry,
)

lab_launch_duration_seconds = Histogram(
    "lab_launch_duration_seconds",
    "Lab launch duration in seconds",
    ["provisioner"],
    buckets=(5, 10, 30, 60, 120, 300),
    registry=registry,
)

labs_reset_total = Counter(
    "labs_reset_total",
    "Total labs reset",
    ["scenario"],
    registry=registry,
)

labs_destroyed_total = Counter(
    "labs_destroyed_total",
    "Total labs destroyed",
    ["scenario", "reason"],
    registry=registry,
)

# ============================================================================
# Authentication Metrics
# ============================================================================

user_logins_total = Counter(
    "user_logins_total",
    "Total user logins",
    ["role", "success"],
    registry=registry,
)

user_sessions_active = Gauge(
    "user_sessions_active",
    "Currently active user sessions",
    ["role"],
    registry=registry,
)

oidc_callback_total = Counter(
    "oidc_callback_total",
    "Total OIDC callbacks",
    ["status"],
    registry=registry,
)

# ============================================================================
# Flag Submission Metrics
# ============================================================================

flags_submitted_total = Counter(
    "flags_submitted_total",
    "Total flag submissions",
    ["scenario", "correct"],
    registry=registry,
)

flags_correct_total = Counter(
    "flags_correct_total",
    "Total correct flags",
    ["scenario"],
    registry=registry,
)

# ============================================================================
# Job Queue Metrics
# ============================================================================

jobs_queued_total = Counter(
    "jobs_queued_total",
    "Total jobs queued",
    ["job_type"],
    registry=registry,
)

jobs_completed_total = Counter(
    "jobs_completed_total",
    "Total jobs completed",
    ["job_type", "status"],
    registry=registry,
)

jobs_duration_seconds = Histogram(
    "jobs_duration_seconds",
    "Job execution duration in seconds",
    ["job_type"],
    buckets=(1, 5, 10, 30, 60, 300),
    registry=registry,
)

jobs_queue_depth = Gauge(
    "jobs_queue_depth",
    "Current job queue depth",
    ["job_type"],
    registry=registry,
)

# ============================================================================
# Database Metrics
# ============================================================================

db_connection_pool_size = Gauge(
    "db_connection_pool_size",
    "Database connection pool size",
    registry=registry,
)

db_query_duration_seconds = Histogram(
    "db_query_duration_seconds",
    "Database query duration in seconds",
    ["query_type"],
    buckets=(0.001, 0.01, 0.1, 0.5, 1.0),
    registry=registry,
)

db_errors_total = Counter(
    "db_errors_total",
    "Total database errors",
    ["error_type"],
    registry=registry,
)

# ============================================================================
# Audit Metrics
# ============================================================================

audit_events_total = Counter(
    "audit_events_total",
    "Total audit events",
    ["event_type", "actor_role"],
    registry=registry,
)

# ============================================================================
# NetBird Metrics
# ============================================================================

netbird_sync_total = Counter(
    "netbird_sync_total",
    "Total NetBird syncs",
    ["status"],
    registry=registry,
)

netbird_sync_duration_seconds = Histogram(
    "netbird_sync_duration_seconds",
    "NetBird sync duration in seconds",
    registr=registry,
)

netbird_groups = Gauge(
    "netbird_groups",
    "Total NetBird groups",
    registry=registry,
)

netbird_peers = Gauge(
    "netbird_peers",
    "Total NetBird peers",
    registry=registry,
)

# ============================================================================
# System Metrics
# ============================================================================

workers_active = Gauge(
    "workers_active",
    "Number of active worker processes",
    registry=registry,
)

app_start_time = Gauge(
    "app_start_time",
    "Application start time (Unix timestamp)",
    registry=registry,
)
