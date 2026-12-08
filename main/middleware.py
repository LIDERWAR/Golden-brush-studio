"""Security middleware protecting authentication endpoints against brute-force."""
from django.http import HttpResponse

from main.security import check_rate_limit, get_client_ip


class AdminLoginRateLimitMiddleware:
    """Rate-limits POST login attempts against Django Admin (/admin/login/)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == 'POST' and request.path.rstrip('/') == '/admin/login':
            ip = get_client_ip(request)
            if not check_rate_limit('admin_login', ip, limit=12, window_seconds=900):
                return HttpResponse(
                    'Слишком много попыток входа. Пожалуйста, повторите через 15 минут.',
                    status=429,
                    content_type='text/plain; charset=utf-8',
                )
        return self.get_response(request)
