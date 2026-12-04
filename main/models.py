import os
from django.db import models
from django.core.validators import RegexValidator
from main.admin_utils import ALLOWED_VIDEO_EXTENSIONS, is_raw_camera_title, validate_video_upload

metrika_validator = RegexValidator(
    regex=r'^\d{5,15}$',
    message='Номер счетчика Яндекс.Метрики должен содержать только цифры (от 5 до 15 знаков).'
)

class Partner(models.Model):
    name = models.CharField('Название бюро / партнера', max_length=150)
    partner_type = models.CharField('Тип партнера', max_length=150, blank=True, help_text='Например: Архитектурное бюро, Девелопер клубных домов')
    description = models.TextField('Описание совместных проектов', blank=True)
    website_url = models.URLField('Ссылка на сайт / соцсети', blank=True)
    order = models.PositiveIntegerField('Порядок отображения', default=0)
    is_active = models.BooleanField('Показывать на сайте', default=True)

    class Meta:
        verbose_name = 'Партнер'
        verbose_name_plural = 'Партнеры студии'
        ordering = ['order', 'name']

    def __str__(self):
        return f"{self.name} ({self.partner_type})"


class HomePageConfig(models.Model):
    """
    Единая панель управления текстовым и визуальным контентом главной страницы
    и общими настройками студии Golden Brush Studio.
    Singleton-модель: в базе хранится 1 запись.
    """
    # 1. Hero-блок и 3 Портала
    hero_eyebrow = models.CharField(
        'Hero: Надстрочник',
        max_length=200,
        default='',
        blank=True
    )
    hero_title = models.CharField(
        'Hero: Главный заголовок',
        max_length=200,
        default='Художественно-декоративные работы под ключ',
        blank=True
    )
    hero_bg_image = models.ImageField(
        'Hero: Загрузить фоновое фото',
        upload_to='home/',
        blank=True,
        null=True,
        help_text='Загрузите фото с компьютера через кнопку «Выберите файл»'
    )
    hero_bg_image_url = models.CharField(
        'Hero: Резервный URL / путь',
        max_length=255,
        default='/static/images/hero_plaster_texture.jpg',
        blank=True
    )

    portal1_title = models.CharField('Портал 1: Заголовок', max_length=150, default='Наши проекты', blank=True)
    portal1_link = models.CharField('Портал 1: Ссылка', max_length=200, default='/projects/', blank=True)
    portal1_image = models.ImageField(
        'Портал 1: Загрузить фото',
        upload_to='home/',
        blank=True,
        null=True,
        help_text='Загрузите фото с компьютера через кнопку «Выберите файл»'
    )
    portal1_img_url = models.CharField('Портал 1: Резервный URL / путь', max_length=255, default='/static/images/case_bar_coyote.jpg', blank=True)

    portal2_title = models.CharField('Портал 2: Заголовок', max_length=150, default='Декоративные покрытия и роспись стен', blank=True)
    portal2_link = models.CharField('Портал 2: Ссылка', max_length=200, default='/materials/', blank=True)
    portal2_image = models.ImageField(
        'Портал 2: Загрузить фото',
        upload_to='home/',
        blank=True,
        null=True,
        help_text='Загрузите фото с компьютера через кнопку «Выберите файл»'
    )
    portal2_img_url = models.CharField('Портал 2: Резервный URL / путь', max_length=255, default='/static/images/mat_mural.jpg', blank=True)

    portal3_title = models.CharField('Портал 3: Заголовок', max_length=150, default='Арт-галерея', blank=True)
    portal3_link = models.CharField('Портал 3: Ссылка', max_length=200, default='/gallery/', blank=True)
    portal3_image = models.ImageField(
        'Портал 3: Загрузить фото',
        upload_to='home/',
        blank=True,
        null=True,
        help_text='Загрузите фото с компьютера через кнопку «Выберите файл»'
    )
    portal3_img_url = models.CharField('Портал 3: Резервный URL / путь', max_length=255, default='/static/images/art_canvas.jpg', blank=True)

    # 2. Процесс мастерской (Reel & Метрики)
    process_badge = models.CharField('Процесс: Подпись на бейдже', max_length=150, default='Мастерская Golden Brush Studio', blank=True)
    process_eyebrow = models.CharField('Процесс: Надстрочник', max_length=200, default='Процесс создания', blank=True)
    process_title = models.CharField('Процесс: Заголовок', max_length=200, default='Мастерская и авторские техники', blank=True)
    process_video_url = models.CharField('Процесс: Видео (URL ролика или mp4)', max_length=255, blank=True, default='')

    metric1_val = models.CharField('Метрика 1: Число', max_length=50, default='25+', blank=True)
    metric1_lbl = models.CharField('Метрика 1: Подпись', max_length=100, default='лет практики в декоре и росписи', blank=True)
    metric2_val = models.CharField('Метрика 2: Число', max_length=50, default='200+', blank=True)
    metric2_lbl = models.CharField('Метрика 2: Подпись', max_length=100, default='реализованных объектов', blank=True)
    metric3_val = models.CharField('Метрика 3: Число', max_length=50, default='100%', blank=True)
    metric3_lbl = models.CharField('Метрика 3: Подпись', max_length=100, default='ручное нанесение мастерами', blank=True)

    # 3. Реставрационный блок (Превью на главной)
    restoration_eyebrow = models.CharField('Реставрация: Надстрочник', max_length=200, default='Мастерство & Наследие', blank=True)
    restoration_title = models.CharField('Реставрация: Заголовок', max_length=200, default='Реставрация и оформление', blank=True)
    restoration_desc = models.TextField('Реставрация: Описание', default='Восстановление архитектурных элементов, лепного декора, мебели, позолоты и авторских поверхностей на объектах любого масштаба.', blank=True)
    restoration_image = models.ImageField(
        'Реставрация: Загрузить фото',
        upload_to='home/',
        blank=True,
        null=True,
        help_text='Загрузите фото с компьютера через кнопку «Выберите файл»'
    )
    restoration_img_url = models.CharField('Реставрация: Резервный URL / путь', max_length=255, default='/static/images/restoration_craft.jpg', blank=True)

    # 4. Внутренние разделы: Калькулятор покрытий (/materials/)
    calc_guarantee_text = models.CharField('Калькулятор: Текст гарантии под кнопкой', max_length=255, default='Бесплатный выезд технолога с образцами по Москве и МО • Замер и точная смета', blank=True)

    # 5. Прямые контакты и соцсети студии
    contact_phone = models.CharField('Телефон для связи', max_length=50, default='+7 (495) 890-44-22', blank=True)
    contact_email = models.EmailField('Email', default='welcome@gbstudio.ru', blank=True)
    contact_address = models.CharField('Адрес студии / мастерской', max_length=255, default='Москва, Центр дизайна ARTPLAY / Мастерская на Яузе', blank=True)
    telegram_url = models.CharField('Ссылка Telegram', max_length=200, default='https://t.me/gbstudio', blank=True)
    whatsapp_url = models.CharField('Ссылка / номер WhatsApp', max_length=200, default='https://wa.me/74958904422', blank=True)
    yandex_metrika_id = models.CharField(
        'Номер счетчика Яндекс.Метрики',
        max_length=50,
        blank=True,
        default='',
        validators=[metrika_validator],
        help_text='Например: 99123456. При указании счетчик и цели аналитики подключаются автоматически.'
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Контент главной страницы & Настройки'
        verbose_name_plural = 'Главная страница & Настройки'

    def __str__(self):
        return f"Golden Brush Studio — Тексты и настройки (обновлено {self.updated_at.strftime('%d.%m.%Y')})"

    @property
    def get_hero_bg_image(self):
        if self.hero_bg_image:
            return self.hero_bg_image.url
        return self.hero_bg_image_url or '/static/images/hero_plaster_texture.jpg'

    @property
    def get_portal1_img(self):
        if self.portal1_image:
            return self.portal1_image.url
        return self.portal1_img_url or '/static/images/case_bar_coyote.jpg'

    @property
    def get_portal2_img(self):
        if self.portal2_image:
            return self.portal2_image.url
        return self.portal2_img_url or '/static/images/mat_mural.jpg'

    @property
    def get_portal3_img(self):
        if self.portal3_image:
            return self.portal3_image.url
        return self.portal3_img_url or '/static/images/art_canvas.jpg'

    @property
    def get_restoration_img(self):
        if self.restoration_image:
            return self.restoration_image.url
        return self.restoration_img_url or '/static/images/restoration_craft.jpg'

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if not obj:
            obj = cls.objects.create()
        return obj

    def get_active_videos(self):
        """Returns serialized workshop video clips (with legacy process_video_url fallback)."""
        default_badge = self.process_badge or 'Мастерская Golden Brush Studio'
        items = []
        for vid in self.videos.filter(is_active=True).order_by('order', 'id'):
            src = vid.get_video_src
            if not src:
                continue
            raw_title = (vid.title or '').strip()
            clean_title = '' if is_raw_camera_title(raw_title) else raw_title
            items.append({
                'id': vid.id,
                'title': clean_title or default_badge,
                'src': src,
                'poster': vid.poster.url if vid.poster else '/static/images/fresco_texture.jpg',
                'is_direct': vid.is_direct_video,
            })
        if not items and self.process_video_url:
            src = self.process_video_url.strip()
            ext = os.path.splitext(src.split('?', 1)[0])[1].lower()
            items.append({
                'id': 0,
                'title': default_badge,
                'src': src,
                'poster': '/static/images/fresco_texture.jpg',
                'is_direct': ext in ALLOWED_VIDEO_EXTENSIONS,
            })
        return items


class WorkshopVideo(models.Model):
    """Короткий ролик процесса работы мастерской (плейлист до 10 видео на главной)."""
    home_config = models.ForeignKey(
        HomePageConfig,
        on_delete=models.CASCADE,
        related_name='videos',
        verbose_name='Настройки главной',
    )
    title = models.CharField('Название / сюжет (необязательно)', max_length=150, blank=True)
    video_file = models.FileField(
        'Видеофайл (MP4 / WebM)',
        upload_to='workshop_videos/',
        blank=True,
        null=True,
        validators=[validate_video_upload],
        help_text='Короткий ролик 10–25 сек в формате MP4 (H.264), до 50 МБ.',
    )
    video_url = models.CharField(
        'Или ссылка на ролик (MP4 / VK / Rutube embed)',
        max_length=255,
        blank=True,
        default='',
    )
    poster = models.ImageField(
        'Превью-картинка (необязательно)',
        upload_to='workshop_videos/posters/',
        blank=True,
        null=True,
    )
    order = models.PositiveIntegerField('Порядок', default=0)
    is_active = models.BooleanField('Показывать на сайте', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Видеоролик мастерской'
        verbose_name_plural = 'Видео мастерской (до 10 роликов)'
        ordering = ['order', 'id']

    def __str__(self):
        return self.title or f"Ролик мастерской #{self.id or 'новый'}"

    @property
    def get_video_src(self):
        if self.video_file:
            return self.video_file.url
        return (self.video_url or '').strip()

    @property
    def is_direct_video(self):
        if self.video_file:
            return True
        src = (self.video_url or '').split('?', 1)[0].strip().lower()
        return os.path.splitext(src)[1] in ALLOWED_VIDEO_EXTENSIONS
