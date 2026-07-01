from prometheus_client import Histogram

HTTP_REQUEST_LATENCY = Histogram(
    'http_request_latency_seconds',
    'HTTP request latency',
    ['method', 'path']
)
