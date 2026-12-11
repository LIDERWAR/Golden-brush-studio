from django import forms
from django.contrib import admin
from main.admin_utils import (
    MultipleVideoField,
    extract_video_title,
    handle_bulk_video_upload,
)
from .models import Partner, HomePageConfig, WorkshopVideo, AboutPhoto


def _make_extra_videos_field():
    return MultipleVideoField(
        required=False,
        label='Загрузить сразу несколько роликов (MP4, до 10 шт.)',
        help_text=(
            'Выберите сразу до 10 коротких роликов (10–25 сек, формат MP4, до 50 МБ каждый), '
            'удерживая Ctrl или Shift. После нажатия «Сохранить» они появятся в окне мастерской на главной.'
        ),
    )


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'partner_type', 'order', 'is_active')
    list_filter = ('partner_type', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('name', 'partner_type', 'description')
    ordering = ('order', 'name')


class WorkshopVideoAdminForm(forms.ModelForm):
    extra_videos = _make_extra_videos_field()

    class Meta:
        model = WorkshopVideo
        exclude = ('home_config',)

    def clean(self):
        cleaned = super().clean()
        video_file = cleaned.get('video_file')
        video_url = (cleaned.get('video_url') or '').strip()
        extra_files = cleaned.get('extra_videos') or []
        if not video_file and not video_url and not extra_files:
            raise forms.ValidationError(
                'Загрузите один или несколько MP4-роликов (либо укажите ссылку на видео).'
            )
        return cleaned


@admin.register(WorkshopVideo)
class WorkshopVideoAdmin(admin.ModelAdmin):
    form = WorkshopVideoAdminForm
    list_display = ('title_display', 'source_type', 'order', 'is_active', 'created_at')
    list_editable = ('order', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('title', 'video_url')
    ordering = ('order', 'id')

    fieldsets = (
        ('Массовая загрузка роликов (до 10 шт. за раз)', {
            'fields': ('extra_videos',),
            'description': 'Можно сразу выбрать от 1 до 10 MP4-файлов пачкой — остальные поля заполнятся автоматически.'
        }),
        ('Или один ролик / настройка порядка', {
            'fields': ('title', 'video_file', 'video_url', 'poster', 'order', 'is_active'),
        }),
    )

    @admin.display(description='Ролик')
    def title_display(self, obj):
        return obj.title or f'Ролик мастерской #{obj.id}'

    @admin.display(description='Источник')
    def source_type(self, obj):
        if obj.video_file:
            return 'Файл MP4 на сервере'
        if obj.video_url:
            return 'Внешняя ссылка'
        return '—'

    def save_model(self, request, obj, form, change):
        if not obj.home_config_id:
            obj.home_config = HomePageConfig.get_solo()
        extra_files = list(form.cleaned_data.get('extra_videos') or [])
        if not obj.video_file and not (obj.video_url or '').strip() and extra_files:
            first_file = extra_files.pop(0)
            obj.video_file = first_file
            if not obj.title:
                obj.title = extract_video_title(first_file)
        elif obj.video_file and not obj.title:
            obj.title = extract_video_title(obj.video_file)
        super().save_model(request, obj, form, change)
        if extra_files:
            handle_bulk_video_upload(
                request,
                obj.home_config,
                form,
                WorkshopVideo,
                'home_config',
                files_override=extra_files,
            )


class HomePageConfigAdminForm(forms.ModelForm):
    extra_videos = _make_extra_videos_field()

    class Meta:
        model = HomePageConfig
        fields = '__all__'


class WorkshopVideoInline(admin.TabularInline):
    model = WorkshopVideo
    extra = 0
    fields = ('title', 'video_file', 'video_url', 'poster', 'order', 'is_active')
    verbose_name_plural = 'Загруженные видеоролики (чтобы удалить ролик, отметьте «Удалить» справа и нажмите «Сохранить»)'


class AboutPhotoInline(admin.TabularInline):
    model = AboutPhoto
    extra = 1
    fields = ('image', 'caption', 'order', 'is_active')
    verbose_name_plural = 'Дополнительные фотографии для окна блока «О нас»'


@admin.register(HomePageConfig)
class HomePageConfigAdmin(admin.ModelAdmin):
    form = HomePageConfigAdminForm
    inlines = [AboutPhotoInline, WorkshopVideoInline]
    fieldsets = (
        ('1. Главный экран (Hero) и направления', {
            'fields': (
                'hero_eyebrow',
                'hero_title',
                'hero_subtitle',
                ('hero_bg_image', 'hero_bg_image_url'),
                ('portal1_title', 'portal1_link'),
                ('portal1_image', 'portal1_img_url'),
                ('portal2_title', 'portal2_link'),
                ('portal2_image', 'portal2_img_url'),
                ('portal3_title', 'portal3_link'),
                ('portal3_image', 'portal3_img_url'),
            ),
            'description': 'Первый экран сайта и 3 больших интерактивных окна. Нажмите «Выберите файл», чтобы загрузить фото с компьютера, либо укажите резервный путь.'
        }),
        ('2. Секция Мастерской (Плейлист до 10 видео и показатели)', {
            'fields': (
                'process_badge',
                'process_eyebrow',
                'process_title',
                'extra_videos',
                'process_video_url',
                ('metric1_val', 'metric1_lbl'),
                ('metric2_val', 'metric2_lbl'),
                ('metric3_val', 'metric3_lbl'),
            ),
            'description': 'Загрузите до 10 коротких MP4-роликов пачкой или редактируйте список в таблице ниже — они будут автоматически обновляться и чередоваться в окне мастерской.'
        }),
        ('3. Блок и страница «О нас» (История мастерской и фото)', {
            'fields': (
                'about_title',
                'about_text',
                'about_full_text',
                ('about_image', 'about_img_url'),
            ),
            'description': 'Краткий текст выводится на главной, подробный текст и галерея — на отдельной странице «О нас» (/about/). Дополнительные фотографии можно загрузить в таблице выше.'
        }),
        ('4. Реставрация (Блок на главной странице)', {
            'fields': (
                'restoration_eyebrow',
                'restoration_title',
                'restoration_desc',
                ('restoration_image', 'restoration_img_url'),
            )
        }),
        ('5. Калькулятор материалов (раздел /materials/)', {
            'classes': ('collapse',),
            'fields': (
                'calc_guarantee_text',
            ),
            'description': 'Служебное поле (сейчас раздел покрытий работает в режиме витрины без фиксированных цен).'
        }),
        ('6. Прямые контакты и соцсети', {
            'fields': (
                'contact_phone',
                'contact_phone_secondary',
                'contact_email',
                'contact_address',
                'telegram_url',
                'whatsapp_url',
                'yandex_metrika_id',
            )
        }),
    )

    def has_add_permission(self, request):
        return not HomePageConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        handle_bulk_video_upload(request, obj, form, WorkshopVideo, 'home_config')
