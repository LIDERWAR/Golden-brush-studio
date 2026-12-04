from django import forms
from django.contrib import admin
from main.admin_utils import (
    MultipleImageField,
    handle_bulk_image_upload,
    render_cover_preview,
    render_list_thumb,
)
from .models import Project, ProjectCategory, ProjectImage


class ProjectAdminForm(forms.ModelForm):
    extra_photos = MultipleImageField(
        required=False,
        label='Загрузить сразу несколько доп. фото (пачкой)',
        help_text=(
            'Выберите сразу несколько фотографий объекта (удерживая Ctrl или Shift). '
            'После нажатия «Сохранить» они автоматически добавятся во внутреннюю галерею ниже '
            'и будут открываться в окне детального просмотра на сайте.'
        ),
    )

    class Meta:
        model = Project
        fields = '__all__'


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 0
    fields = ('image_thumb', 'image', 'image_url', 'caption', 'order')
    readonly_fields = ('image_thumb',)
    verbose_name_plural = 'Загруженные доп. фото проекта (чтобы удалить фото, отметьте «Удалить» справа и нажмите «Сохранить»)'

    @admin.display(description='Миниатюра')
    def image_thumb(self, obj):
        return render_list_thumb(obj.get_image, size_style='width: 56px; height: 40px;')


@admin.register(ProjectCategory)
class ProjectCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    form = ProjectAdminForm
    list_display = (
        'image_preview',
        'title',
        'category',
        'photos_count',
        'area_sqm',
        'year',
        'is_featured',
        'order',
    )
    list_display_links = ('image_preview', 'title')
    list_filter = ('category', 'is_featured', 'year')
    search_fields = ('title', 'client_name', 'location', 'short_description', 'scope_of_work')
    list_editable = ('is_featured', 'order')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('display_preview',)
    inlines = [ProjectImageInline]

    fieldsets = (
        ('Параметры объекта', {
            'fields': ('title', 'slug', 'category', 'client_name', 'location', 'area_sqm', 'year', 'duration', 'is_featured', 'order')
        }),
        ('Основное (фоновое) фото и загрузка галереи', {
            'fields': ('display_preview', 'image', 'image_url', 'extra_photos'),
            'description': (
                '«Фото объекта» — это основное (фоновое) фото для главной витрины. '
                'Чтобы загрузить сразу несколько ракурсов внутрь проекта («рассмотреть вглубь»), '
                'выберите файлы в поле «Загрузить сразу несколько доп. фото» или добавляйте по одному в таблице ниже.'
            ),
        }),
        ('Описание и перечень работ', {
            'fields': ('short_description', 'scope_of_work')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('gallery_images')

    @admin.display(description='Фото')
    def image_preview(self, obj):
        return render_list_thumb(obj.get_image, size_style='width: 52px; height: 38px;')

    @admin.display(description='Галерея')
    def photos_count(self, obj):
        extra = len(obj.gallery_images.all())
        if extra:
            return f'Обложка + {extra} доп.'
        return 'Только обложка'

    @admin.display(description='Текущая обложка на сайте')
    def display_preview(self, obj):
        return render_cover_preview(obj.get_image)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        handle_bulk_image_upload(request, obj, form, ProjectImage, 'project')
