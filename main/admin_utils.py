from django import forms
from django.contrib import messages
from django.db.models import Max
from django.utils.html import format_html


class MultipleImageInput(forms.FileInput):
    """HTML <input type='file' multiple accept='image/*'> compatible with Django 5+/6+."""
    allow_multiple_selected = True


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


def handle_bulk_image_upload(request, obj, form, image_model, fk_field_name, field_name='extra_photos'):
    """Creates gallery image records for every file uploaded via bulk field."""
    files = form.cleaned_data.get(field_name) or []
    if not files:
        return 0

    existing_max = (
        image_model.objects.filter(**{fk_field_name: obj})
        .aggregate(Max('order'))
        .get('order__max')
    )
    start_order = existing_max if existing_max is not None else 0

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
            photos.append({
                'url': img_url,
                'caption': getattr(extra, 'caption', '') or '',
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
