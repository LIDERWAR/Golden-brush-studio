"""Shared security helpers: sanitization, URL/upload validation, IP extraction and rate limiting."""
import json
import os
import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

from django import forms
from django.core.cache import cache
from django.core.exceptions import ValidationError


SAFE_HTML_TAGS = frozenset({
    'p', 'br', 'b', 'strong', 'i', 'em', 'u', 's', 'del',
    'ul', 'ol', 'li', 'h2', 'h3', 'h4', 'blockquote',
    'a', 'img', 'hr', 'span', 'div', 'pre', 'code',
    'figure', 'figcaption', 'cite',
})
VOID_HTML_TAGS = frozenset({'br', 'hr', 'img'})
STRIPPED_CONTAINER_TAGS = frozenset({
    'script', 'style', 'iframe', 'object', 'embed', 'svg', 'math', 'form', 'noscript',
})

ALLOWED_PORTAL_IMAGE_EXTENSIONS = frozenset({'.jpg', '.jpeg', '.png', '.webp'})
ALLOWED_PORTAL_DOC_EXTENSIONS = frozenset({
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt', '.jpg', '.jpeg', '.png', '.webp', '.zip',
})

_JSON_SCRIPT_TRANS = str.maketrans({
    '<': r'\u003C',
    '>': r'\u003E',
    '&': r'\u0026',
})


def safe_json_dumps(value):
    """Serializes Python objects to JSON safe for embedding inside HTML <script> tags."""
    return json.dumps(value, ensure_ascii=False).translate(_JSON_SCRIPT_TRANS)


def is_safe_http_url(url, allow_relative=True):
    """Validates that a URL uses http/https or a local relative path (blocks javascript:/data:)."""
    if not url or not isinstance(url, str):
        return False
    cleaned = re.sub(r'[\x00-\x20]+', '', url).strip()
    if not cleaned:
        return False
    if cleaned.startswith('//'):
        return False
    try:
        parsed = urlsplit(cleaned)
    except ValueError:
        return False
    scheme = parsed.scheme.lower()
    if scheme in ('http', 'https'):
        return bool(parsed.netloc)
    if not scheme and not parsed.netloc and allow_relative:
        return cleaned.startswith('/') or cleaned.startswith('#')
    return False


class _WhitelistHTMLSanitizer(HTMLParser):
    """Lightweight HTML sanitizer allowing only safe editorial tags without inline scripts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip_depth = 0
        self.tag_stack = []

    def handle_starttag(self, tag, attrs):
        tag_l = tag.lower()
        if tag_l in STRIPPED_CONTAINER_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth or tag_l not in SAFE_HTML_TAGS:
            return

        safe_attrs = []
        has_rel = False
        has_target_blank = False
        for key, val in attrs:
            if not key:
                continue
            attr_name = key.lower().strip()
            attr_val = '' if val is None else str(val)
            if attr_name.startswith('on') or attr_name in ('style', 'srcdoc', 'formaction'):
                continue
            if tag_l == 'a' and attr_name == 'href':
                if is_safe_http_url(attr_val, allow_relative=True):
                    safe_attrs.append(('href', attr_val.strip()))
            elif tag_l == 'a' and attr_name == 'target' and attr_val in ('_blank', '_self'):
                safe_attrs.append(('target', attr_val))
                if attr_val == '_blank':
                    has_target_blank = True
            elif tag_l == 'a' and attr_name == 'rel':
                has_rel = True
                safe_attrs.append(('rel', 'noopener noreferrer'))
            elif tag_l == 'img' and attr_name == 'src':
                if is_safe_http_url(attr_val, allow_relative=True):
                    safe_attrs.append(('src', attr_val.strip()))
            elif attr_name in ('alt', 'title', 'class') and len(attr_val) <= 300:
                safe_attrs.append((attr_name, attr_val))

        if tag_l == 'a' and has_target_blank and not has_rel:
            safe_attrs.append(('rel', 'noopener noreferrer'))

        attrs_str = ''.join(f' {k}="{escape(v, quote=True)}"' for k, v in safe_attrs)
        self.parts.append(f'<{tag_l}{attrs_str}>')
        if tag_l not in VOID_HTML_TAGS:
            self.tag_stack.append(tag_l)

    def handle_startendtag(self, tag, attrs):
        tag_l = tag.lower()
        if tag_l in VOID_HTML_TAGS:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag_l = tag.lower()
        if tag_l in STRIPPED_CONTAINER_TAGS:
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return
        if self.skip_depth or tag_l not in SAFE_HTML_TAGS or tag_l in VOID_HTML_TAGS:
            return
        if tag_l in self.tag_stack:
            while self.tag_stack:
                opened = self.tag_stack.pop()
                self.parts.append(f'</{opened}>')
                if opened == tag_l:
                    break

    def handle_data(self, data):
        if not self.skip_depth and data:
            self.parts.append(escape(data, quote=False))

    def get_clean_html(self):
        while self.tag_stack:
            self.parts.append(f'</{self.tag_stack.pop()}>')
        return ''.join(self.parts)


def sanitize_html(raw_html):
    """Returns sanitized HTML suitable for editorial article bodies."""
    if not raw_html:
        return ''
    parser = _WhitelistHTMLSanitizer()
    parser.feed(str(raw_html))
    parser.close()
    return parser.get_clean_html()


def normalize_phone_number(phone_raw):
    """Validates and normalizes a Russian or international phone string to display format."""
    cleaned_raw = str(phone_raw or '').strip()
    if not cleaned_raw:
        return False, None, 'Пожалуйста, укажите контактный телефон'
    digits = re.sub(r'\D', '', cleaned_raw)
    if len(digits) < 10 or len(digits) > 15:
        return False, None, 'Пожалуйста, введите корректный номер телефона (не менее 10 цифр)'
    if len(set(digits)) <= 2:
        return False, None, 'Пожалуйста, укажите действительный номер телефона'
    if len(digits) == 11 and digits[0] in ('7', '8'):
        formatted = f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"
    elif len(digits) == 10:
        formatted = f"+7 ({digits[0:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:10]}"
    else:
        formatted = f"+{digits}"
    return True, formatted, None


def get_client_ip(request):
    """Extracts client IP from Nginx X-Real-IP / X-Forwarded-For or REMOTE_ADDR."""
    real_ip = (request.META.get('HTTP_X_REAL_IP') or '').strip()
    if real_ip:
        return real_ip
    xff = (request.META.get('HTTP_X_FORWARDED_FOR') or '').strip()
    if xff:
        return xff.split(',')[0].strip()
    return (request.META.get('REMOTE_ADDR') or 'unknown').strip()


def check_rate_limit(scope, key, limit, window_seconds):
    """Increments cache counter and returns True if request stays within rate limit."""
    cache_key = f'rl:{scope}:{key}'
    added = cache.add(cache_key, 1, timeout=window_seconds)
    if added:
        return True
    try:
        count = cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, 1, timeout=window_seconds)
        return True
    return count <= limit


def is_auth_blocked(scope, key, max_attempts=7):
    """Checks whether an authentication identifier or IP is temporarily locked out."""
    cache_key = f'auth_fail:{scope}:{key}'
    return (cache.get(cache_key) or 0) >= max_attempts


def record_auth_failure(scope, key, window_seconds=900):
    """Records a failed authentication attempt in cache."""
    cache_key = f'auth_fail:{scope}:{key}'
    if cache.add(cache_key, 1, timeout=window_seconds):
        return 1
    try:
        return cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, 1, timeout=window_seconds)
        return 1


def clear_auth_failures(scope, key):
    """Clears stored failed authentication counter on successful login."""
    cache.delete(f'auth_fail:{scope}:{key}')


def validate_portal_image_upload(uploaded_file, max_mb=15):
    """Validates portal photo upload extension, size and Pillow image integrity."""
    if not uploaded_file:
        raise ValidationError('Файл изображения не выбран.')
    ext = os.path.splitext(uploaded_file.name or '')[1].lower()
    if ext not in ALLOWED_PORTAL_IMAGE_EXTENSIONS:
        raise ValidationError('Допустимы только изображения JPG, PNG или WebP.')
    if getattr(uploaded_file, 'size', 0) > max_mb * 1024 * 1024:
        raise ValidationError(f'Размер фотографии превышает {max_mb} МБ.')
    return forms.ImageField().clean(uploaded_file)


def validate_portal_document_upload(uploaded_file, max_mb=30):
    """Validates portal contract/document extension and size."""
    if not uploaded_file:
        raise ValidationError('Файл документа не выбран.')
    ext = os.path.splitext(uploaded_file.name or '')[1].lower()
    if ext not in ALLOWED_PORTAL_DOC_EXTENSIONS:
        raise ValidationError('Недопустимый формат документа. Разрешены PDF, DOCX, XLSX, JPG, PNG, ZIP.')
    if getattr(uploaded_file, 'size', 0) > max_mb * 1024 * 1024:
        raise ValidationError(f'Размер документа превышает {max_mb} МБ.')
    return uploaded_file
