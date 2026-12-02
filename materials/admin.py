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
        label='Загрузить сразу несколько доп. фото / образцов (пачкой)',
        help_text=(
            'Выберите сразу несколько фотографий похожих выкрасов, оттенков или фактур '
            '(удерживая Ctrl или Shift). После нажатия «Сохранить» они автоматически добавятся '
            'во внутреннюю галерею и будут открываться внизу окна при просмотре покрытия.'
        ),
    )

    class Meta:
        model = DecorativeMaterial
        fields = '__all__'


class MaterialSampleImageInline(admin.TabularInline):
    model = MaterialSampleImage
    extra = 1
    fields = ('image_thumb', 'image', 'title', 'order')
    readonly_fields = ('image_thumb',)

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
        ('Основные параметры покрытия', {
            'fields': (
                'name',
                'slug',
                'category',
                'badge',
                'order',
                'is_active',
            )
        }),
        ('Главное фото и массовая загрузка образцов', {
            'fields': (
                'display_preview',
                'image',
                'image_url',
                'extra_photos',
            ),
            'description': (
                '«Главное фото выкраса / текстуры» отображается в основном окне витрины. '
                'Чтобы добавить похожие образцы, цвета и фактуры внутрь окна («вглубь»), '
                'выберите сразу несколько файлов в поле «Загрузить сразу несколько доп. фото» или добавляйте в таблицу ниже.'
            ),
        }),
        ('Описания и эстетика', {
            'fields': (
                'short_desc',
                'full_desc',
            ),
            'description': '«Краткое описание» — подпись на витрине. «Подробное описание» — текст внутри карточки покрытия.'
        }),
        ('Технические характеристики', {
            'fields': (
                'composition',
                'application_areas',
                'fire_rating',
                'moisture_resistance',
            )
        }),
        ('Служебные параметры (скрыты на витрине — цены индивидуальны)', {
            'classes': ('collapse',),
            'fields': (
                'price_per_sqm',
                'material_cost_ratio',
                'speed_sqm_per_day',
                'show_in_calculator',
            ),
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
