from django import forms
from django.contrib import admin
from main.admin_utils import (
    MultipleVideoField,
    handle_bulk_video_upload,
)
from .models import Partner, HomePageConfig, WorkshopVideo


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'partner_type', 'order', 'is_active')
    list_filter = ('partner_type', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('name', 'partner_type', 'description')
    ordering = ('order', 'name')


class HomePageConfigAdminForm(forms.ModelForm):
    extra_videos = MultipleVideoField(
        required=False,
        label='Загрузить сразу несколько роликов (MP4, до 10 шт.)',
        help_text=(
            'Выберите сразу до 10 коротких роликов (10–25 сек, формат MP4, до 50 МБ каждый) '
            'удерживая Ctrl или Shift. После сохранения они будут чередоваться в окне мастерской на главной.'
        ),
    )

    class Meta:
        model = HomePageConfig
        fields = '__all__'


class WorkshopVideoInline(admin.TabularInline):
    model = WorkshopVideo
    extra = 1
    fields = ('title', 'video_file', 'video_url', 'poster', 'order', 'is_active')


@admin.register(HomePageConfig)
class HomePageConfigAdmin(admin.ModelAdmin):
    form = HomePageConfigAdminForm
    inlines = [WorkshopVideoInline]
    fieldsets = (
        ('1. Главный экран (Hero) и 3 Портала', {
            'fields': (
                'hero_eyebrow',
                'hero_title',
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
        ('3. Реставрация (Блок на главной странице)', {
            'fields': (
                'restoration_eyebrow',
                'restoration_title',
                'restoration_desc',
                ('restoration_image', 'restoration_img_url'),
            )
        }),
        ('4. Калькулятор материалов (раздел /materials/)', {
            'classes': ('collapse',),
            'fields': (
                'calc_guarantee_text',
            ),
            'description': 'Служебное поле (сейчас раздел покрытий работает в режиме витрины без фиксированных цен).'
        }),
        ('5. Прямые контакты и соцсети', {
            'fields': (
                'contact_phone',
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
