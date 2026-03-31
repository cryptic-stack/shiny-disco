"""
Prometheus metrics middleware for FastAPI.

Automatically tracks:
- Request counts and status codes
- Response times
- Endpoint latencies
"""

import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from packages.common.metrics import http_requests_total, http_request_duration_seconds

logger = logging.getLogger(__name__)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware for collecting Prometheus metrics."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """
        Process request and collect metrics.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip metrics collection for metrics endpoint itself
        if request.url.path == "/metrics":
            return await call_next(request)
        
        # Get endpoint path (without query string)
        path = request.url.path or "/"
        method = request.method
        
        # Measure request processing time
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            status_code = response.status_code
            
            # Record metrics
            http_requests_total.labels(
                method=method,
                endpoint=path,
                status=status_code,
            ).inc()
            
            http_request_duration_seconds.labels(
                method=method,
                endpoint=path,
            ).observe(duration)
            
            # Add metrics headers
            response.headers["X-Process-Time"] = str(duration)
            
            return response
        
        except Exception as exc:
            duration = time.time() - start_time
            
            # Record failed requests
            http_requests_total.labels(
                method=method,
                endpoint=path,
                status=500,
            ).inc()
            
            http_request_duration_seconds.labels(
                method=method,
                endpoint=path,
            ).observe(duration)
            
            logger.exception(f"Error processing {method} {path}")
            raise
