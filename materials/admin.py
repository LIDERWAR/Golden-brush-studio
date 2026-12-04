from django import forms
from django.contrib import admin
from main.admin_utils import (
    MultipleImageField,
    handle_bulk_image_upload,
    render_cover_preview,
    render_list_thumb,
)
from .models import MaterialCategory, DecorativeMaterial, MaterialSampleImage


class MaterialAdminForm(forms.ModelForm):
    extra_photos = MultipleImageField(
        required=False,
        label='Загрузить сразу несколько доп. фото (пачкой)',
        help_text=(
            'Выберите сразу несколько фотографий фактур, росписи или готовых интерьеров '
            '(удерживая Ctrl или Shift). После нажатия «Сохранить» они автоматически добавятся '
            'во внутреннюю галерею и будут открываться внизу окна при просмотре.'
        ),
    )

    class Meta:
        model = DecorativeMaterial
        fields = '__all__'


class MaterialSampleImageInline(admin.TabularInline):
    model = MaterialSampleImage
    extra = 0
    fields = ('image_thumb', 'image', 'title', 'order')
    readonly_fields = ('image_thumb',)
    verbose_name_plural = 'Загруженные доп. фото (чтобы удалить фото, отметьте «Удалить» справа и нажмите «Сохранить»)'

    @admin.display(description='Миниатюра')
    def image_thumb(self, obj):
        return render_list_thumb(obj.get_image, size_style='width: 56px; height: 40px;')


@admin.register(MaterialCategory)
class MaterialCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('order', 'name')


@admin.register(DecorativeMaterial)
class DecorativeMaterialAdmin(admin.ModelAdmin):
    form = MaterialAdminForm
    list_display = (
        'image_preview',
        'name',
        'photos_count',
        'badge',
        'is_active',
        'order',
    )
    list_display_links = ('image_preview', 'name')
    list_filter = ('category', 'is_active')
    list_editable = (
        'badge',
        'is_active',
        'order',
    )
    search_fields = ('name', 'short_desc', 'full_desc', 'composition')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('display_preview',)
    inlines = [MaterialSampleImageInline]

    fieldsets = (
        ('Основные параметры', {
            'fields': (
                'name',
                'slug',
                'category',
                'order',
                'is_active',
            )
        }),
        ('Главное фото и массовая загрузка фото', {
            'fields': (
                'display_preview',
                'image',
                'image_url',
                'extra_photos',
            ),
            'description': (
                '«Главное фото» отображается в основном окне витрины. '
                'Чтобы добавить дополнительные фотографии и примеры внутрь окна («вглубь»), '
                'выберите сразу несколько файлов в поле «Загрузить сразу несколько доп. фото (пачкой)». '
                'Удалить уже загруженные фото можно в таблице ниже, отметив галочку «Удалить» справа и нажав «Сохранить».'
            ),
        }),
        ('Дополнительные описания и характеристики (необязательно)', {
            'classes': ('collapse',),
            'fields': (
                'badge',
                'short_desc',
                'full_desc',
                'composition',
                'application_areas',
                'fire_rating',
                'moisture_resistance',
                'price_per_sqm',
                'material_cost_ratio',
                'speed_sqm_per_day',
                'show_in_calculator',
            ),
            'description': 'Раздел работает в минималистичном визуальном режиме без цен и лишнего текста.'
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('gallery_images')

    @admin.display(description='Образец')
    def image_preview(self, obj):
        return render_list_thumb(obj.display_image, size_style='width: 52px; height: 38px;')

    @admin.display(description='Галерея')
    def photos_count(self, obj):
        extra = len(obj.gallery_images.all())
        if extra:
            return f'Обложка + {extra} доп.'
        return 'Только обложка'

    @admin.display(description='Текущий образец на сайте')
    def display_preview(self, obj):
        return render_cover_preview(obj.display_image)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        handle_bulk_image_upload(request, obj, form, MaterialSampleImage, 'material')
