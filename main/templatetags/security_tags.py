import re
from urllib.parse import quote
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


@register.filter(name='tg_href')
def tg_href_filter(base_url, prefill_text='Здравствуйте! Пишу с сайта ЭКИПАЖ по поводу проекта.'):
    """Builds a Telegram deep link with URL-encoded pre-filled draft message text."""
    base = str(base_url or '').strip() or 'https://t.me/moibeliyden1'
    base = base.split('?', 1)[0].rstrip('/')
    text = str(prefill_text or '').strip()
    if not text:
        return base
    return f'{base}?text={quote(text)}'
