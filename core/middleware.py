# core/middleware.py
from django.http import HttpResponse
import base64
from .metrics import HTTP_REQUEST_LATENCY

class MetricsAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == '/metrics':
            auth_header = request.META.get('HTTP_AUTHORIZATION')
            
            expected = (
                'Basic ' +
                base64.b64encode(b'prometheus:supersecret123').decode()
            )

            if auth_header != expected:
                response = HttpResponse(status=401)
                response['WWW-Authenticate'] = 'Basic realm="metrics"'
                return response
        return self.get_response(request)

class PrometheusTimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        with HTTP_REQUEST_LATENCY.labels(
            request.method,
            request.path
        ).time():
            response = self.get_response(request)
        return response