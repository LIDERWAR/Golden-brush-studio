import hmac
import json
import logging
import re

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from projects.models import Project, ProjectCategory
from gallery.models import Artwork, ArtworkCategory
from articles.models import Article, Exhibition
from materials.models import DecorativeMaterial
from materials.views import build_single_direction_window
from main.models import Partner, HomePageConfig
from main.security import check_rate_limit, get_client_ip, normalize_phone_number, safe_json_dumps
from leads.models import Lead
from leads.services import (
    get_max_webhook_secret,
    get_telegram_webhook_secret,
    handle_max_webhook_update,
    handle_telegram_webhook_update,
    send_lead_notifications,
)

logger = logging.getLogger(__name__)

ALLOWED_LEAD_SOURCES = frozenset(dict(Lead.SOURCE_CHOICES).keys()) | {'contact_modal'}

def index(request):
    """Главная страница: B2B Fit-Out генподряд, Конфигуратор сметы, Кейсы, Мастерская и Арт-Галерея"""
    projects = Project.objects.filter(is_featured=True).select_related('category')
    categories = ProjectCategory.objects.all()
    artworks = Artwork.objects.filter(is_featured=True).select_related('category')[:4]
    articles = Article.objects.filter(is_published=True, is_featured=True)[:3]
    exhibitions = Exhibition.objects.all()[:4]
    materials = DecorativeMaterial.objects.filter(is_active=True, show_in_calculator=True).order_by('order', 'id')
    all_materials = list(
        DecorativeMaterial.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('gallery_images')
        .order_by('order', 'id')
    )
    direction_window = build_single_direction_window(all_materials)
    partners = Partner.objects.filter(is_active=True).order_by('order', 'id')
    home_config = HomePageConfig.get_solo()
    workshop_videos = home_config.get_active_videos()
    about_photos = home_config.get_about_photos()
    
    context = {
        'projects': projects,
        'categories': categories,
        'artworks': artworks,
        'articles': articles,
        'exhibitions': exhibitions,
        'materials': materials,
        'direction_window': direction_window,
        'partners': partners,
        'home_config': home_config,
        'workshop_videos': workshop_videos,
        'workshop_videos_json': safe_json_dumps(workshop_videos),
        'about_photos': about_photos,
        'about_photos_json': safe_json_dumps(about_photos),
    }
    return render(request, 'index.html', context)

def gallery_view(request):
    """Выделенная страница Арт-Галереи Александра Попыкина: 3 направления (Живопись и графика, Керамика, Арт-объекты)"""
    category_slug = request.GET.get('category', '').strip()
    all_artworks = list(
        Artwork.objects.all()
        .select_related('category')
        .prefetch_related('gallery_images')
        .order_by('order', 'id')
    )
    
    cat_keys = [
        ('paintings-graphics', 'Живопись и графика', 'Крупноформатная станковая живопись на льняных холстах и камерная графика тушью.'),
        ('ceramics', 'Керамика', 'Скульптурные интерьерные вазы и сосуды из шамотной глины, высокотемпературный обжиг.'),
        ('art-objects', 'Арт-объекты', 'Монолитные арт-столики из микроцемента, рельефные стеновые панно и малые архитектурные формы.')
    ]
    
    flagship_categories = []
    for slug, title, desc in cat_keys:
        cat_items = [a for a in all_artworks if a.category.slug == slug]
        if cat_items:
            items_json = []
            for a in cat_items:
                items_json.append({
                    'id': a.id,
                    'title': a.title,
                    'slug': a.slug,
                    'image': a.get_image,
                    'photos': a.get_photos(),
                    'year': f"{a.year} г.",
                    'medium': a.medium,
                    'dimensions': a.dimensions,
                    'curator_note': a.curator_note,
                    'price': a.formatted_price,
                    'category_name': a.category.name,
                })
            flagship_categories.append({
                'slug': slug,
                'name': title,
                'description': desc,
                'artworks': cat_items,
                'count': len(cat_items),
                'primary_artwork': cat_items[0],
                'items_json': safe_json_dumps(items_json),
            })

    filtered_artworks = all_artworks
    if category_slug:
        filtered_artworks = [a for a in all_artworks if a.category.slug == category_slug]

    categories = ArtworkCategory.objects.all()
    home_config = HomePageConfig.get_solo()
    
    context = {
        'artworks': filtered_artworks,
        'all_artworks': all_artworks,
        'flagship_categories': flagship_categories,
        'categories': categories,
        'current_category': category_slug,
        'home_config': home_config,
    }
    return render(request, 'gallery.html', context)

def about_view(request):
    """Отдельная страница «О нас»: история мастерской ЭКИПАЖ, команда, принципы и выставочная хроника"""
    home_config = HomePageConfig.get_solo()
    about_photos = home_config.get_about_photos()
    exhibitions = Exhibition.objects.all()[:6]
    context = {
        'home_config': home_config,
        'about_photos': about_photos,
        'about_photos_json': safe_json_dumps(about_photos),
        'exhibitions': exhibitions,
    }
    return render(request, 'about.html', context)

def contacts_view(request):
    """Выделенная страница контактов студии Equipage Studio"""
    home_config = HomePageConfig.get_solo()
    context = {
        'home_config': home_config,
    }
    return render(request, 'contacts.html', context)

def privacy_view(request):
    """Страница политики конфиденциальности и обработки персональных данных (152-ФЗ)"""
    home_config = HomePageConfig.get_solo()
    return render(request, 'privacy.html', {'home_config': home_config})

def consent_view(request):
    """Отдельное согласие на обработку персональных данных (ст. 9 152-ФЗ)"""
    home_config = HomePageConfig.get_solo()
    return render(request, 'consent.html', {'home_config': home_config})

def marketing_consent_view(request):
    """Согласие на получение информационных и рекламных сообщений (ст. 18 38-ФЗ)"""
    home_config = HomePageConfig.get_solo()
    return render(request, 'marketing_consent.html', {'home_config': home_config})

def offer_view(request):
    """Условия оказания услуг и пользовательское соглашение (ГК РФ, ЗоЗПП)"""
    home_config = HomePageConfig.get_solo()
    return render(request, 'offer.html', {'home_config': home_config})

def journal_list(request):
    """Журнал Мастерской / Atelier Journal: авторские заметки, Work in Progress, фактуры и события"""
    category_filter = request.GET.get('category', '').strip()
    articles = Article.objects.filter(is_published=True)
    if category_filter:
        articles = articles.filter(category=category_filter)
        
    categories = Article.CATEGORY_CHOICES
    
    context = {
        'articles': articles,
        'categories': categories,
        'current_category': category_filter,
    }
    return render(request, 'journal.html', context)

def _serialize_project(p):
    """Serializes Project and its gallery photos for showcase & modal JSON."""
    return {
        'id': p.id,
        'title': p.title,
        'slug': p.slug,
        'url': p.get_absolute_url(),
        'image': p.get_image,
        'photos': p.get_photos(),
        'location': p.location,
        'area': f"{p.area_sqm} м²" if p.area_sqm else "",
        'duration': p.duration,
        'short_desc': p.short_description,
        'scope': p.get_scope_list()[:3],
        'category_name': p.category.name,
        'category_slug': p.category.slug,
    }


def projects_list(request):
    """Раздел «Наши проекты»: флагманские направления (Бары, рестораны и офисы, Частные апартаменты) + единое окно слайд-шоу"""
    category_slug = request.GET.get('category', '').strip()
    all_projects = list(
        Project.objects.all()
        .select_related('category')
        .prefetch_related('gallery_images')
        .order_by('order', 'id')
    )
    
    cat_keys = [
        ('bars-restaurants', 'Бары, рестораны и офисы', 'Культовые сетевые бары Coyote Ugly (4 заведения), ресторан «Горыныч», штаб-квартиры корпораций и концептуальные гастро-проекты.'),
        ('residences', 'Частные апартаменты', 'Комплексная отделка и декоративные минеральные поверхности в элитных апартаментах и пентхаусах.')
    ]
    
    flagship_categories = []
    for slug, title, desc in cat_keys:
        cat_projects = [p for p in all_projects if p.category.slug == slug]
        if cat_projects:
            items_json = [_serialize_project(p) for p in cat_projects]
            flagship_categories.append({
                'slug': slug,
                'name': title,
                'description': desc,
                'projects': cat_projects,
                'count': len(cat_projects),
                'primary_project': cat_projects[0],
                'items_json': safe_json_dumps(items_json),
            })
            
    filtered_projects = all_projects
    if category_slug:
        filtered_projects = [p for p in all_projects if p.category.slug == category_slug]

    unified_projects = [_serialize_project(p) for p in all_projects]

    categories = ProjectCategory.objects.all()

    context = {
        'projects': filtered_projects,
        'all_projects': all_projects,
        'flagship_categories': flagship_categories,
        'unified_projects': unified_projects,
        'unified_projects_json': safe_json_dumps(unified_projects),
        'categories': categories,
        'current_category': category_slug,
    }
    return render(request, 'projects_list.html', context)

def project_detail(request, slug):
    """Детальная страница кейса / объекта"""
    project = get_object_or_404(Project.objects.prefetch_related('gallery_images'), slug=slug)
    related_projects = Project.objects.exclude(id=project.id)[:3]
    return render(request, 'project_detail.html', {
        'project': project,
        'project_photos': project.get_photos(),
        'related_projects': related_projects,
    })

def article_detail(request, slug):
    """Страница записи Журнала Мастерской / публикации"""
    article = get_object_or_404(Article, slug=slug, is_published=True)
    process_images = article.process_images.all()
    related_articles = Article.objects.filter(is_published=True).exclude(id=article.id)[:3]
    return render(request, 'article_detail.html', {
        'article': article,
        'process_images': process_images,
        'related_articles': related_articles
    })

def _parse_bool_flag(value):
    """Normalizes checkbox / JSON boolean values sent from frontend forms."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in ('1', 'true', 'on', 'yes', 'да')


def _parse_lead_payload(request):
    """Safely extracts JSON or form payload from lead endpoints."""
    content_type = (request.content_type or '').split(';')[0].strip().lower()
    if content_type == 'application/json':
        return json.loads(request.body or b'{}')
    return request.POST


def _check_lead_rate_limit(request):
    """Limits public lead submissions per IP to prevent CRM/Telegram flooding."""
    ip = get_client_ip(request)
    return check_rate_limit('public_lead', ip, limit=15, window_seconds=600)


def _lead_error_response(exc, endpoint_name):
    """Logs internal lead processing exceptions and returns a safe generic error response."""
    if isinstance(exc, json.JSONDecodeError):
        return JsonResponse({'success': False, 'error': 'Некорректный формат данных запроса.'}, status=400)
    logger.exception("Unhandled error in %s", endpoint_name)
    return JsonResponse({'success': False, 'error': 'Временная ошибка при отправке заявки. Пожалуйста, свяжитесь с нами по телефону.'}, status=500)


def validate_and_clean_lead_data(data):
    """
    Валидация согласия 152-ФЗ, телефона и фильтрация спам-ботов через honeypot-ловушку.
    Возвращает: (is_valid, cleaned_phone, is_bot, error_msg)
    """
    # 1. Проверка поля-ловушки honeypot (скрыто для человека, но заполняется спам-ботами)
    honeypot = data.get('website_check', '') or data.get('website_url_check', '') or data.get('website_hp', '')
    if honeypot and str(honeypot).strip():
        return False, None, True, 'Spam detected'

    # 2. Обязательное отдельное согласие на обработку персональных данных (ст. 9 152-ФЗ)
    has_pd_consent = _parse_bool_flag(data.get('pd_consent')) or _parse_bool_flag(data.get('consent'))
    if not has_pd_consent:
        return False, None, False, 'Пожалуйста, подтвердите согласие на обработку персональных данных'

    name = str(data.get('name', '')).strip()
    phone_raw = str(data.get('phone', '')).strip()
    email = str(data.get('email', '')).strip()

    if not name:
        return False, None, False, 'Пожалуйста, укажите контактное имя'
    if len(name) > 150:
        return False, None, False, 'Имя не должно превышать 150 символов'
    if not phone_raw:
        return False, None, False, 'Пожалуйста, укажите контактный телефон'
    if email:
        try:
            validate_email(email)
        except ValidationError:
            return False, None, False, 'Пожалуйста, укажите корректный email'

    # 3. Очистка и валидация телефона
    phone_ok, cleaned_phone, phone_err = normalize_phone_number(phone_raw)
    if not phone_ok:
        return False, None, False, phone_err

    return True, cleaned_phone, False, None


def _create_lead_and_notify(data, **lead_kwargs):
    """Persists lead with explicit 152-FZ / 38-FZ consent flags and dispatches Telegram/MAX alerts."""
    marketing_consent = _parse_bool_flag(data.get('marketing_consent'))
    lead = Lead.objects.create(
        pd_consent=True,
        marketing_consent=marketing_consent,
        consent_timestamp=timezone.now(),
        **lead_kwargs,
    )
    send_lead_notifications(lead)
    return lead


@require_POST
def submit_quiz_lead(request):
    """Прием заявки из интерактивного конфигуратора предварительного расчета сметы объекта"""
    try:
        if not _check_lead_rate_limit(request):
            return JsonResponse({'success': False, 'error': 'Слишком много запросов. Повторите через несколько минут.'}, status=429)
        data = _parse_lead_payload(request)

        is_valid, cleaned_phone, is_bot, error_msg = validate_and_clean_lead_data(data)
        if is_bot:
            return JsonResponse({'success': True, 'lead_id': 0, 'message': 'Заявка принята!'})
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg}, status=400)

        name = str(data.get('name', '')).strip()[:150]
        phone = cleaned_phone
        company = str(data.get('company', '')).strip()[:200]
        email = str(data.get('email', '')).strip()[:254]
        object_type = str(data.get('object_type', '')).strip()[:100]
        area_range = str(data.get('area_range', '')).strip()[:100]
        service_needed = str(data.get('service_needed', '')).strip()[:255]
        timeline = str(data.get('timeline', '')).strip()[:100]
        message = str(data.get('message', '') or data.get('comments', '')).strip()[:4000]
        estimated_cost = str(data.get('estimated_cost', '')).strip()[:100]
        raw_source = str(data.get('source', 'quiz')).strip()[:50]
        source = raw_source if raw_source in ALLOWED_LEAD_SOURCES else 'quiz'

        lead = _create_lead_and_notify(
            data,
            name=name,
            phone=phone,
            company=company,
            email=email,
            object_type=object_type,
            area_range=area_range,
            service_needed=service_needed,
            timeline=timeline,
            estimated_cost=estimated_cost,
            message=message,
            source=source,
            status='new',
            manager_notes='Заявка с сайта. Требуется обратный звонок руководителя проекта Наталии Татаринцевой.',
        )

        return JsonResponse({
            'success': True,
            'lead_id': lead.id,
            'message': 'Заявка успешно принята! Руководитель коммерческого направления Наталия свяжется с вами в ближайшее время.'
        })
    except Exception as e:
        return _lead_error_response(e, 'submit_quiz_lead')

@require_POST
def submit_sample_box(request):
    """Заказ физического кейса образцов фактурных покрытий для архитекторов и девелоперов"""
    try:
        if not _check_lead_rate_limit(request):
            return JsonResponse({'success': False, 'error': 'Слишком много запросов. Повторите через несколько минут.'}, status=429)
        data = _parse_lead_payload(request)

        is_valid, cleaned_phone, is_bot, error_msg = validate_and_clean_lead_data(data)
        if is_bot:
            return JsonResponse({'success': True, 'lead_id': 0, 'message': 'Заказ принят!'})
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg}, status=400)

        name = str(data.get('name', '')).strip()[:150]
        phone = cleaned_phone
        company = str(data.get('company', '')).strip()[:200]
        address = str(data.get('address', '')).strip()[:500]

        lead = _create_lead_and_notify(
            data,
            name=name,
            phone=phone,
            company=company,
            message=f"Заказ кейса образцов. Адрес доставки кейса: {address}"[:4000],
            source='sample_box',
            status='new',
            manager_notes='Наталия: Заказ образцов фактур для архитектора/дизайнера. Подготовить бокс и отправить курьером/СДЭК.',
        )

        return JsonResponse({
            'success': True,
            'lead_id': lead.id,
            'message': 'Заказ кейса образцов принят! Мы свяжемся с вами для подтверждения курьерской доставки.'
        })
    except Exception as e:
        return _lead_error_response(e, 'submit_sample_box')

@require_POST
def submit_art_inquiry(request):
    """Запрос на резервирование произведения искусства или авторский проект монументального панно"""
    try:
        if not _check_lead_rate_limit(request):
            return JsonResponse({'success': False, 'error': 'Слишком много запросов. Повторите через несколько минут.'}, status=429)
        data = _parse_lead_payload(request)

        is_valid, cleaned_phone, is_bot, error_msg = validate_and_clean_lead_data(data)
        if is_bot:
            return JsonResponse({'success': True, 'lead_id': 0, 'message': 'Запрос принят!'})
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg}, status=400)

        name = str(data.get('name', '')).strip()[:150]
        phone = cleaned_phone
        artwork_title = str(data.get('artwork_title', '')).strip()[:200]
        artwork_id = str(data.get('artwork_id', '')).strip()[:40]
        message = str(data.get('message', '')).strip()[:3000]

        lead_message = f"Резерв произведения: «{artwork_title}» (ID #{artwork_id})."
        if message:
            lead_message += f"\nПожелания заказчика: {message}"

        lead = _create_lead_and_notify(
            data,
            name=name,
            phone=phone,
            message=lead_message[:4000],
            source='art_inquiry',
            status='new',
            manager_notes=f'Запрос на резерв произведения Александра Попыкина: «{artwork_title}». Согласовать условия показа в мастерской.',
        )

        return JsonResponse({
            'success': True,
            'lead_id': lead.id,
            'message': f'Запрос на резервирование «{artwork_title}» принят! Мы свяжемся с вами для согласования деталей.'
        })
    except Exception as e:
        return _lead_error_response(e, 'submit_art_inquiry')

@require_POST
def submit_art_fitting(request):
    """Заявка на бесплатную примерку картин в интерьере заказчика"""
    try:
        if not _check_lead_rate_limit(request):
            return JsonResponse({'success': False, 'error': 'Слишком много запросов. Повторите через несколько минут.'}, status=429)
        data = _parse_lead_payload(request)

        is_valid, cleaned_phone, is_bot, error_msg = validate_and_clean_lead_data(data)
        if is_bot:
            return JsonResponse({'success': True, 'lead_id': 0, 'message': 'Заявка принята!'})
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg}, status=400)

        name = str(data.get('name', '')).strip()[:150]
        phone = cleaned_phone
        address = str(data.get('address', '')).strip()[:500]
        artworks_selected = str(data.get('artworks_selected', '')).strip()[:500]
        message = str(data.get('message', '')).strip()[:2500]

        lead_msg = f"Заявка на БЕСПЛАТНУЮ ПРИМЕРКУ КАРТИН В ИНТЕРЬЕРЕ.\nАдрес доставки: {address or 'Не указан'}\nПолотна для примерки: {artworks_selected or 'Подборка куратора'}"
        if message:
            lead_msg += f"\nПожелания / интерьер: {message}"

        lead = _create_lead_and_notify(
            data,
            name=name,
            phone=phone,
            message=lead_msg[:4000],
            source='art_fitting',
            status='new',
            manager_notes='Бесплатная примерка картин на объекте. Согласовать удобное время визита и отобрать полотна в мастерской.',
        )

        return JsonResponse({
            'success': True,
            'lead_id': lead.id,
            'message': 'Заявка на примерку полотен принята! Мы свяжемся с вами в кратчайшие сроки для согласования времени доставки.'
        })
    except Exception as e:
        return _lead_error_response(e, 'submit_art_fitting')

@require_POST
def submit_calculator_lead(request):
    """Заявка из калькулятора расчета стоимости покрытий по площади стен"""
    try:
        if not _check_lead_rate_limit(request):
            return JsonResponse({'success': False, 'error': 'Слишком много запросов. Повторите через несколько минут.'}, status=429)
        data = _parse_lead_payload(request)

        is_valid, cleaned_phone, is_bot, error_msg = validate_and_clean_lead_data(data)
        if is_bot:
            return JsonResponse({'success': True, 'lead_id': 0, 'message': 'Расчет принят!'})
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg}, status=400)

        name = str(data.get('name', '')).strip()[:150]
        phone = cleaned_phone
        material = str(data.get('material', '')).strip()[:255]
        area_sqm = str(data.get('area_sqm', '')).strip()[:80]
        estimated_cost = str(data.get('estimated_cost', '')).strip()[:100]
        message = str(data.get('message', '')).strip()[:3000]

        lead_msg = f"Расчет из калькулятора материалов:\nПокрытие: {material}\nПлощадь стен: {area_sqm} м²\nОриентировочная сумма: {estimated_cost}"
        if message:
            lead_msg += f"\nКомментарий: {message}"

        lead = _create_lead_and_notify(
            data,
            name=name,
            phone=phone,
            service_needed=material,
            area_range=f"{area_sqm} м²"[:100],
            estimated_cost=estimated_cost,
            message=lead_msg[:4000],
            source='calculator',
            status='new',
            manager_notes='Расчет по калькулятору поверхностей. Согласовать выезд технолога с планшетами выкрасов.',
        )

        return JsonResponse({
            'success': True,
            'lead_id': lead.id,
            'message': 'Расчет зафиксирован! Мы свяжемся с вами для подтверждения параметров и бесплатного предоставления образцов.'
        })
    except Exception as e:
        return _lead_error_response(e, 'submit_calculator_lead')


def fonts_presentation(request):
    """Интерактивная презентация шрифтовой айдентики для согласования с заказчиком"""
    return render(request, 'fonts_presentation.html')


def partners_view(request):
    """Выделенная страница Партнёрской программы: архитекторам, дизайнерам, девелоперам и заказ красок со скидкой"""
    partners = Partner.objects.filter(is_active=True).order_by('order', 'id')
    home_config = HomePageConfig.get_solo()
    context = {
        'partners': partners,
        'home_config': home_config,
    }
    return render(request, 'partners.html', context)


@require_POST
def submit_partner_inquiry(request):
    """Заявка на партнерство от архитектора / дизайнера / девелопера"""
    try:
        if not _check_lead_rate_limit(request):
            return JsonResponse({'success': False, 'error': 'Слишком много запросов. Повторите через несколько минут.'}, status=429)
        data = _parse_lead_payload(request)

        is_valid, cleaned_phone, is_bot, error_msg = validate_and_clean_lead_data(data)
        if is_bot:
            return JsonResponse({'success': True, 'lead_id': 0, 'message': 'Партнёрская заявка принята!'})
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg}, status=400)

        name = str(data.get('name', '')).strip()[:150]
        phone = cleaned_phone
        company = str(data.get('company', '')).strip()[:200]
        role = str(data.get('role', 'Архитектор / Дизайнер')).strip()[:120]
        message = str(data.get('message', '')).strip()[:3000]

        lead_msg = f"Партнёрская заявка:\nРоль: {role}\nБюро/Компания: {company}"
        if message:
            lead_msg += f"\nПожелания / проекты: {message}"

        lead = _create_lead_and_notify(
            data,
            name=name,
            phone=phone,
            company=company,
            service_needed=f"Партнёрство: {role}"[:255],
            message=lead_msg[:4000],
            source='sample_box',
            status='new',
            manager_notes='Запрос на партнёрскую программу. Направить кейс образцов и условия агентского вознаграждения.',
        )

        return JsonResponse({
            'success': True,
            'lead_id': lead.id,
            'message': 'Партнёрская заявка принята! Мы свяжемся с вами для передачи каталогов и согласования доставки кейса образцов.'
        })
    except Exception as e:
        return _lead_error_response(e, 'submit_partner_inquiry')


@require_POST
def submit_paint_order(request):
    """Заказ интерьерных красок официального партнера с персональной клубной скидкой ЭКИПАЖ (12%)"""
    try:
        if not _check_lead_rate_limit(request):
            return JsonResponse({'success': False, 'error': 'Слишком много запросов. Повторите через несколько минут.'}, status=429)
        data = _parse_lead_payload(request)

        is_valid, cleaned_phone, is_bot, error_msg = validate_and_clean_lead_data(data)
        if is_bot:
            return JsonResponse({'success': True, 'lead_id': 0, 'message': 'Заказ на краску зафиксирован!'})
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg}, status=400)

        name = str(data.get('name', '')).strip()[:150]
        phone = cleaned_phone
        liters = str(data.get('liters', '10')).strip()[:30]
        area = str(data.get('area', '60')).strip()[:30]
        color_code = str(data.get('color_code', 'Подбор по RAL / NCS')).strip()[:120]
        discount_price = str(data.get('discount_price', '')).strip()[:100]
        address = str(data.get('address', '')).strip()[:500]

        order_msg = (
            f"Заказ красок партнера со скидкой ЭКИПАЖ (12%):\n"
            f"Литраж: {liters} л (на площадь ~{area} м²)\n"
            f"Цвет / Колеровка: {color_code}\n"
            f"Ориентировочная сумма со скидкой: {discount_price}\n"
            f"Адрес доставки / Шоурум: {address}"
        )

        lead = _create_lead_and_notify(
            data,
            name=name,
            phone=phone,
            service_needed=f"Заказ красок партнера: {liters} л"[:255],
            area_range=f"{area} м²"[:100],
            estimated_cost=discount_price,
            message=order_msg[:4000],
            source='quick_call',
            status='new',
            manager_notes='Заказ краски партнера по клубной скидке ЭКИПАЖ. Передать заявку в салон красок для комплектации.',
        )

        return JsonResponse({
            'success': True,
            'lead_id': lead.id,
            'message': 'Заказ на краску со скидкой 12% зафиксирован! Менеджер партнерского салона свяжется для подтверждения колеровки и доставки.'
        })
    except Exception as e:
        return _lead_error_response(e, 'submit_paint_order')


def robots_txt(request):
    """Генерация файла robots.txt для поисковых систем (Яндекс, Google)"""
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /portal/",
        "Disallow: /api/",
        "",
        "Host: https://equipage-studio.ru",
        "Sitemap: https://equipage-studio.ru/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def sitemap_xml(request):
    """Динамическая генерация XML-карты сайта (sitemap.xml)"""
    base_url = "https://equipage-studio.ru"

    static_pages = [
        ('/', '1.0', 'weekly'),
        ('/projects/', '0.9', 'weekly'),
        ('/materials/', '0.9', 'weekly'),
        ('/gallery/', '0.9', 'weekly'),
        ('/about/', '0.8', 'monthly'),
        ('/partners/', '0.8', 'monthly'),
        ('/journal/', '0.8', 'weekly'),
        ('/contacts/', '0.7', 'monthly'),
        ('/privacy/', '0.3', 'yearly'),
        ('/consent/', '0.3', 'yearly'),
        ('/marketing-consent/', '0.2', 'yearly'),
        ('/offer/', '0.3', 'yearly'),
    ]

    urls = []
    # 1. Основные разделы
    for path, priority, changefreq in static_pages:
        urls.append(f"""  <url>
    <loc>{base_url}{path}</loc>
    <changefreq>{changefreq}</changefreq>
    <priority>{priority}</priority>
  </url>""")

    # 2. Проекты портфолио
    try:
        for p in Project.objects.all():
            urls.append(f"""  <url>
    <loc>{base_url}/projects/{p.slug}/</loc>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>""")
    except Exception:
        pass

    # 3. Декоративные покрытия
    try:
        for m in DecorativeMaterial.objects.filter(is_active=True):
            urls.append(f"""  <url>
    <loc>{base_url}/materials/{m.slug}/</loc>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>""")
    except Exception:
        pass

    # 4. Статьи Журнала Мастерской
    try:
        for art in Article.objects.filter(is_published=True):
            urls.append(f"""  <url>
    <loc>{base_url}/journal/{art.slug}/</loc>
    <changefreq>monthly</changefreq>
    <priority>0.7</priority>
  </url>""")
    except Exception:
        pass

    xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{chr(10).join(urls)}
</urlset>"""

    return HttpResponse(xml_content.strip(), content_type="application/xml; charset=utf-8")


@csrf_exempt
@require_POST
def telegram_bot_webhook(request):
    """Receives authenticated Telegram Bot API updates and bridges dialogs to studio managers."""
    expected_secret = get_telegram_webhook_secret()
    if not expected_secret:
        return JsonResponse({'ok': False, 'error': 'Bot not configured'}, status=503)

    provided_secret = (request.headers.get('X-Telegram-Bot-Api-Secret-Token') or '').strip()
    if not provided_secret or not hmac.compare_digest(provided_secret, expected_secret):
        return JsonResponse({'ok': False, 'error': 'Forbidden'}, status=403)

    try:
        payload = json.loads(request.body or b'{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

    result = handle_telegram_webhook_update(payload, via_webhook=True)
    webhook_reply = result.pop('webhook_reply', None)
    if webhook_reply:
        return JsonResponse(webhook_reply)
    return JsonResponse({'ok': True, **result})


@csrf_exempt
@require_POST
def max_bot_webhook(request):
    """Receives authenticated MAX Bot API webhook updates and forwards studio leads."""
    expected_secret = get_max_webhook_secret()
    if not expected_secret:
        return JsonResponse({'ok': False, 'error': 'MAX bot not configured'}, status=503)

    provided_secret = (
        request.headers.get('X-Max-Bot-Api-Secret')
        or request.headers.get('X-Max-Bot-Api-Secret-Token')
        or ''
    ).strip()
    if not provided_secret or not hmac.compare_digest(provided_secret, expected_secret):
        return JsonResponse({'ok': False, 'error': 'Forbidden'}, status=403)

    try:
        payload = json.loads(request.body or b'{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

    result = handle_max_webhook_update(payload)
    return JsonResponse({'ok': True, **result})
