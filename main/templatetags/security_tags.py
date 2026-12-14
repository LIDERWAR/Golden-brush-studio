import re
from django import template
from django.utils.safestring import mark_safe

from main.security import sanitize_html

register = template.Library()


@register.filter(name='sanitize_html')
def sanitize_html_filter(value):
    """Sanitizes stored article HTML while preserving safe structural tags."""
    return mark_safe(sanitize_html(value))


@register.filter(name='tel_href')
def tel_href_filter(value):
    """Normalizes a formatted phone number for safe tel: links."""
    digits = re.sub(r'\D', '', str(value or ''))
    if len(digits) == 11 and digits[0] == '8':
        digits = '7' + digits[1:]
    elif len(digits) == 10:
        digits = '7' + digits
    return f'tel:+{digits}' if digits else ''
