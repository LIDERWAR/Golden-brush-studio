from django import forms
from django.contrib import admin
from main.admin_utils import (
    MultipleImageField,
    handle_bulk_image_upload,
    render_cover_preview,
    render_list_thumb,
)
from .models import Artwork, ArtworkCategory, ArtworkImage


class ArtworkAdminForm(forms.ModelForm):
    extra_photos = MultipleImageField(
        required=False,
        label='Загрузить сразу несколько доп. фото (пачкой)',
        help_text=(
            'Выберите сразу несколько фотографий (фрагменты фактуры, боковые ракурсы, фото в интерьере) '
            'удерживая Ctrl или Shift. После сохранения они появятся внутри окна просмотра работы на сайте.'
        ),
    )

    class Meta:
        model = Artwork
        fields = '__all__'


class ArtworkImageInline(admin.TabularInline):
    model = ArtworkImage
    extra = 0
    fields = ('image_thumb', 'image', 'image_url', 'caption', 'order')
    readonly_fields = ('image_thumb',)
    verbose_name_plural = 'Загруженные доп. фото и ракурсы (чтобы удалить фото, отметьте «Удалить» справа и нажмите «Сохранить»)'

    @admin.display(description='Миниатюра')
    def image_thumb(self, obj):
        return render_list_thumb(obj.get_image, size_style='width: 56px; height: 40px;')


@admin.register(ArtworkCategory)
class ArtworkCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Artwork)
class ArtworkAdmin(admin.ModelAdmin):
    form = ArtworkAdminForm
    list_display = (
        'image_preview',
        'title',
        'category',
        'photos_count',
        'year',
        'dimensions',
        'status',
        'price',
        'is_featured',
        'order',
    )
    list_display_links = ('image_preview', 'title')
    list_filter = ('category', 'status', 'year', 'is_featured')
    search_fields = ('title', 'medium', 'curator_note')
    list_editable = ('status', 'price', 'is_featured', 'order')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('display_preview',)
    inlines = [ArtworkImageInline]

    fieldsets = (
        ('Параметры произведения', {
            'fields': ('title', 'slug', 'category', 'year', 'dimensions', 'medium', 'status', 'price', 'is_featured', 'order')
        }),
        ('Фотографии и загрузка ракурсов', {
            'fields': ('display_preview', 'image', 'image_url', 'extra_photos', 'curator_note'),
            'description': (
                '«Фото произведения» — основное изображение для карточки галереи. '
                'Для показа фактуры, деталей и видов в интерьере внутри окна просмотра '
                'выберите несколько фото в поле «Загрузить сразу несколько доп. фото» или добавьте в таблицу ниже.'
            ),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('gallery_images')

    @admin.display(description='Фото')
    def image_preview(self, obj):
        return render_list_thumb(obj.get_image, size_style='width: 52px; height: 38px;')

    @admin.display(description='Ракурсы')
    def photos_count(self, obj):
        extra = len(obj.gallery_images.all())
        if extra:
            return f'1 + {extra} доп.'
        return '1 фото'

    @admin.display(description='Текущее фото на сайте')
    def display_preview(self, obj):
        return render_cover_preview(obj.get_image)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        handle_bulk_image_upload(request, obj, form, ArtworkImage, 'artwork')
