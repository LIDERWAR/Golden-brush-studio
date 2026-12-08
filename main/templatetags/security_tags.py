from django import template
from django.utils.safestring import mark_safe

from main.security import sanitize_html

register = template.Library()


@register.filter(name='sanitize_html')
def sanitize_html_filter(value):
    """Sanitizes stored article HTML while preserving safe structural tags."""
    return mark_safe(sanitize_html(value))
