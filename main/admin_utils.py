import os
import re
from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Max
from django.utils.html import format_html


ALLOWED_VIDEO_EXTENSIONS = ('.mp4', '.webm', '.mov', '.m4v')
MAX_VIDEO_UPLOAD_BYTES = 50 * 1024 * 1024
RAW_CAMERA_TITLE_RE = re.compile(
    r'^(?:(?:vid|img|mov|pxl|dcim|dsc|mvi|video|clip|screen|recording|screen[\s_\-]*recording|rpreplay|whatsapp[\s_\-]*video|telegram[\s_\-]*video)[\s_\-]*\d[\d\s_\-]*|[\d\s_\-\.]{5,}|[0-9a-f]{8,})(?:\s*\(\d+\))?$',
    re.IGNORECASE,
)


def is_raw_camera_title(title):
    """Returns True when a string looks like an auto-generated camera/phone filename."""
    cleaned = (title or '').strip()
    if not cleaned:
        return False
    return bool(RAW_CAMERA_TITLE_RE.match(cleaned))


class MultipleFileInput(forms.FileInput):
    """HTML <input type='file' multiple> compatible with Django 5+/6+."""
    allow_multiple_selected = True


class MultipleImageInput(MultipleFileInput):
    """Backward-compatible alias for multiple image file selection."""


class MultipleImageField(forms.FileField):
    """Validates 0..N uploaded image files from a single bulk upload field."""
    widget = MultipleImageInput

    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            'widget',
            MultipleImageInput(attrs={'multiple': True, 'accept': 'image/*'})
        )
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        image_validator = forms.ImageField(required=self.required)
        if not data:
            if self.required:
                image_validator.clean(data, initial)
            return []
        files = data if isinstance(data, (list, tuple)) else [data]
        return [image_validator.clean(item, initial) for item in files if item]


def validate_video_upload(uploaded_file):
    """Validates extension and size limit for uploaded workshop video files."""
    if not uploaded_file:
        return uploaded_file
    ext = os.path.splitext(uploaded_file.name or '')[1].lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise ValidationError(
            f'Файл «{uploaded_file.name}» не поддерживается. Загрузите MP4, WebM или MOV.'
        )
    if getattr(uploaded_file, 'size', 0) > MAX_VIDEO_UPLOAD_BYTES:
        size_mb = uploaded_file.size / (1024 * 1024)
        raise ValidationError(
            f'Видео «{uploaded_file.name}» весит {size_mb:.1f} МБ (максимум сервера 50 МБ).'
        )
    return uploaded_file


class MultipleVideoField(forms.FileField):
    """Validates 0..N uploaded short MP4/WebM/MOV clips from a single bulk field."""
    widget = MultipleFileInput

    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            'widget',
            MultipleFileInput(attrs={'multiple': True, 'accept': 'video/mp4,video/webm,video/quicktime,.mp4,.webm,.mov,.m4v'})
        )
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        base_validator = forms.FileField(required=self.required)
        if not data:
            if self.required:
                base_validator.clean(data, initial)
            return []
        files = data if isinstance(data, (list, tuple)) else [data]
        cleaned = []
        for item in files:
            if not item:
                continue
            validated = base_validator.clean(item, initial)
            validate_video_upload(validated)
            cleaned.append(validated)
        return cleaned


def _get_next_order(model_cls, fk_field_name, obj):
    """Returns next order base from existing child items for bulk appends."""
    existing_max = (
        model_cls.objects.filter(**{fk_field_name: obj})
        .aggregate(Max('order'))
        .get('order__max')
    )
    return existing_max if existing_max is not None else 0


def handle_bulk_image_upload(request, obj, form, image_model, fk_field_name, field_name='extra_photos'):
    """Creates gallery image records for every file uploaded via bulk field."""
    files = form.cleaned_data.get(field_name) or []
    if not files:
        return 0

    start_order = _get_next_order(image_model, fk_field_name, obj)
    for offset, uploaded in enumerate(files, start=1):
        image_model.objects.create(
            **{
                fk_field_name: obj,
                'image': uploaded,
                'order': start_order + offset,
            }
        )

    messages.success(
        request,
        f'Во внутреннюю галерею добавлено фотографий: {len(files)}.'
    )
    return len(files)


def extract_video_title(uploaded_file):
    """Derives clean readable clip title from uploaded video filename, ignoring camera codes."""
    raw_name = os.path.splitext(getattr(uploaded_file, 'name', '') or '')[0]
    cleaned = raw_name.replace('_', ' ').replace('-', ' ').strip()[:150]
    if not cleaned or is_raw_camera_title(cleaned):
        return ''
    return cleaned


def handle_bulk_video_upload(request, obj, form, video_model, fk_field_name, field_name='extra_videos', files_override=None):
    """Creates workshop video playlist items for every uploaded video clip."""
    files = files_override if files_override is not None else (form.cleaned_data.get(field_name) or [])
    if not files:
        return 0

    start_order = _get_next_order(video_model, fk_field_name, obj)
    for offset, uploaded in enumerate(files, start=1):
        video_model.objects.create(
            **{
                fk_field_name: obj,
                'title': extract_video_title(uploaded),
                'video_file': uploaded,
                'order': start_order + offset,
                'is_active': True,
            }
        )

    messages.success(
        request,
        f'В блок мастерской добавлено видеороликов: {len(files)}.'
    )
    return len(files)


def collect_entity_photos(primary_url, extra_images):
    """Returns unified photo dicts [cover, ...extras] for modals and detail views."""
    photos = []
    if primary_url:
        photos.append({
            'url': primary_url,
            'caption': '',
            'is_cover': True,
        })
    for extra in extra_images:
        img_url = extra.get_image
        if img_url:
            caption = getattr(extra, 'caption', '') or getattr(extra, 'title', '') or ''
            photos.append({
                'url': img_url,
                'caption': caption,
                'is_cover': False,
            })
    return photos


def render_list_thumb(url, size_style='width: 56px; height: 40px;'):
    """Renders compact gold-framed thumbnail in admin changelist or inline."""
    if not url:
        return '—'
    return format_html(
        '<img src="{}" style="{} object-fit: cover; border-radius: 4px; border: 1px solid #c5a059; display: block;" />',
        url,
        size_style,
    )


def render_cover_preview(url):
    """Renders larger cover preview card inside admin change form."""
    if not url:
        return 'Основная фотография ещё не выбрана'
    return format_html(
        '<div style="margin-bottom: 8px;">'
        '<img src="{}" style="max-width: 280px; max-height: 180px; object-fit: cover; border-radius: 6px; border: 1px solid #c5a059; box-shadow: 0 4px 15px rgba(0,0,0,0.25);" />'
        '<div style="color: #999; font-size: 11px; margin-top: 4px;">Текущая обложка на сайте: {}</div>'
        '</div>',
        url,
        url,
    )
