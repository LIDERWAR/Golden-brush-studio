import mimetypes
import os
import re
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from main.security import (
    check_rate_limit,
    clear_auth_failures,
    get_client_ip,
    is_auth_blocked,
    is_safe_http_url,
    record_auth_failure,
    validate_portal_document_upload,
    validate_portal_image_upload,
)
from .models import ClientAccount, ProjectContract, ProjectStage, StageUpdatePhoto, ProjectDocument


def get_demo_context():
    """Fallback demo data for showcase and preview if no client is in database yet."""
    return {
        'client': {
            'full_name': 'Евгений Михайлович Воронов',
            'phone': '+7 (985) 211-40-55',
            'company': 'Частный заказчик / Пентхаус',
            'email': 'voronov.art@yandex.ru',
        },
        'project': {
            'title': 'Пентхаус на Патриарших прудах, 240 м²',
            'contract_number': 'GB-2026/09-14',
            'address': 'Москва, Малый Козихинский пер., 12',
            'total_area': '240 м²',
            'total_amount': 850000,
            'paid_amount': 425000,
            'remaining_amount': 425000,
            'progress_percent': 65,
            'status_display': 'В активной работе',
            'lead_artisan': 'Александр Попыкин (Арт-директор)',
            'artisan_phone': '+7 (903) 770-24-62',
            'start_date': '15.09.2026',
            'estimated_completion': '25.10.2026',
        },
        'stages': [
            {
                'step_number': 1,
                'title': 'Выездной аудит и лазерный замер геометрии стен',
                'description': 'Инженерное обследование плоскостей, оценка влажности и несущей способности основания. Протокол замера утвержден.',
                'status': 'completed',
                'status_display': 'Завершен',
                'date_label': '18 сентября 2026',
            },
            {
                'step_number': 2,
                'title': 'Колеровка и согласование авторских образцов (Sample Box)',
                'description': 'Изготовление 4 планшетов с микроцементом и минеральным рельефом. Выбран оттенок «Теплый парижский травертин».',
                'status': 'completed',
                'status_display': 'Завершен',
                'date_label': '22 сентября 2026',
            },
            {
                'step_number': 3,
                'title': 'Адгезионная подготовка основания и армирование',
                'description': 'Нанесение эпоксидного праймера с кварцевым песком, армирование стеклосеткой примыканий в мокрых зонах.',
                'status': 'completed',
                'status_display': 'Завершен',
                'date_label': '26 сентября 2026',
            },
            {
                'step_number': 4,
                'title': 'Художественное нанесение 2 слоев микроцемента',
                'description': 'Ручная формовка минеральной фактуры шпателем, создание бесшовных переходов в мастер-спальне и гостиной.',
                'status': 'in_progress',
                'status_display': 'В работе сейчас',
                'date_label': 'В процессе (сдача слоя 03 октября)',
            },
            {
                'step_number': 5,
                'title': 'Финишная гидрофобизация, полиуретановый лак и сдача',
                'description': 'Нанесение двухкомпонентного матового защитного лака (Италия), проверка светотеневых углов и подписание КС-2.',
                'status': 'pending',
                'status_display': 'Ожидает начала',
                'date_label': '12–15 октября 2026',
            },
        ],
        'photos': [
            {
                'caption': 'Нанесение первого базового слоя микроцемента в гостиной зоне',
                'display_url': '/static/images/hero.jpg',
                'date': '28.09.2026',
            },
            {
                'caption': 'Подготовка образцов фактуры травертина в мастерской',
                'display_url': '/static/images/fresco_texture.jpg',
                'date': '24.09.2026',
            },
            {
                'caption': 'Декоративная расшивка стыков перед нанесением финиша',
                'display_url': '/static/images/restoration_craft.jpg',
                'date': '27.09.2026',
            },
        ],
        'documents': [
            {
                'title': 'Договор подряда №GB-2026/09-14 на выполнение декоративных работ',
                'doc_type_display': 'Договор подряда',
                'size_label': 'PDF, 1.8 МБ',
                'url': '#download-contract',
            },
            {
                'title': 'Согласованная смета и технологическая спецификация материалов',
                'doc_type_display': 'Смета и спецификация',
                'size_label': 'PDF, 850 КБ',
                'url': '#download-estimate',
            },
            {
                'title': 'Акт освидетельствования скрытых работ (грунтовка и армирование)',
                'doc_type_display': 'Акт скрытых работ',
                'size_label': 'PDF, 620 КБ',
                'url': '#download-act',
            },
            {
                'title': 'Официальный сертификат 5-летней гарантии ЭКИПАЖ',
                'doc_type_display': 'Гарантийный сертификат',
                'size_label': 'PDF, 410 КБ',
                'url': '#download-warranty',
            },
        ],
        'tier': {
            'code': 'resident',
            'name': '02. Постоянный партнер (Resident)',
            'client_type_display': 'Архитектурное бюро / Дизайн-студия',
            'discount_materials': 10,
            'discount_works': 5,
            'completed_projects': 1,
            'current_project_number': 2,
            'next_tier_label': 'До статуса «Корпоративный клуб» (материалы 15% / работы 10%)',
            'projects_needed': 1,
            'progress_pct': 66,
            'max_tier': False,
        },
        'has_active_project': True,
        'just_registered': False,
    }


def _normalize_phone_key(phone_str):
    """Extracts canonical digit key from Russian or international phone numbers."""
    digits = re.sub(r'\D', '', phone_str or '')
    if not digits or len(digits) < 10:
        return ''
    if len(digits) == 10:
        return digits
    if len(digits) == 11 and digits[0] in ('7', '8'):
        return digits[1:]
    return digits


def find_client_by_phone(phone_str):
    """Finds a client profile by exact string or canonical normalized phone digits."""
    if not phone_str or phone_str in ('demo', 'master'):
        return None
    exact = ClientAccount.objects.filter(phone=phone_str).first()
    if exact:
        return exact
    target_key = _normalize_phone_key(phone_str)
    if not target_key:
        return None
    for acc in ClientAccount.objects.only('id', 'phone').iterator():
        if _normalize_phone_key(acc.phone) == target_key:
            return ClientAccount.objects.filter(id=acc.id).first()
    return None


def check_is_master(request):
    """Returns True strictly for authenticated Django staff or superuser accounts."""
    user = getattr(request, 'user', None)
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


def _get_session_client(request):
    """Resolves non-demo ClientAccount linked to the current authenticated session."""
    phone = request.session.get('client_phone')
    if phone and phone not in ('demo', 'master'):
        client = find_client_by_phone(phone)
        if client:
            return client
    user = getattr(request, 'user', None)
    if user and user.is_authenticated and hasattr(user, 'client_account'):
        return user.client_account
    return None


def _resolve_portal_context(request):
    """Determines active client, master mode, and demo fallback for portal views."""
    is_master = check_is_master(request)
    all_clients = ClientAccount.objects.all().order_by('-created_at') if is_master else []

    if is_master:
        switch_id = request.GET.get('switch_client') or request.POST.get('switch_client')
        if switch_id:
            request.session['master_active_client_id'] = switch_id

    client = None
    is_demo = False

    if is_master:
        active_id = request.session.get('master_active_client_id')
        if active_id == 'demo':
            is_demo = True
        elif active_id:
            try:
                client = ClientAccount.objects.filter(id=int(active_id)).first()
            except (ValueError, TypeError):
                client = None
        if not client and not is_demo:
            client = ClientAccount.objects.first()
            if client:
                request.session['master_active_client_id'] = client.id
            else:
                is_demo = True
    else:
        client = _get_session_client(request)
        if not client:
            is_demo = True

    return is_master, all_clients, client, is_demo


def portal_login(request):
    active_tab = request.GET.get('tab', 'login')
    if request.method == 'POST':
        client_ip = get_client_ip(request)
        login_type = (request.POST.get('login_type') or '').strip()
        demo = request.POST.get('demo', '')

        # 1. Explicit showcase demo mode
        if demo or request.POST.get('phone', '').strip().lower() == 'demo':
            request.session['client_phone'] = 'demo'
            request.session['is_master_mode'] = False
            return redirect('portal:dashboard')

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        # 2. Curator / Admin authentication strictly via Django staff/superuser credentials
        if login_type == 'master' or (username and password):
            rate_ok = check_rate_limit('portal_master_login', client_ip, limit=15, window_seconds=900)
            block_key = f'{client_ip}:{username.lower()}'
            if not rate_ok or is_auth_blocked('master_ip', client_ip) or is_auth_blocked('master_acct', block_key):
                return render(request, 'portal/login.html', {
                    'error': 'Превышен лимит попыток входа. Пожалуйста, повторите через 15 минут.',
                    'active_tab': 'master',
                    'master_username': username,
                }, status=429)

            if not username or not password:
                return render(request, 'portal/login.html', {
                    'error': 'Укажите логин и пароль администратора.',
                    'active_tab': 'master',
                    'master_username': username,
                })

            user = authenticate(request, username=username, password=password)
            if user is not None and (user.is_staff or user.is_superuser):
                clear_auth_failures('master_ip', client_ip)
                clear_auth_failures('master_acct', block_key)
                django_login(request, user)
                request.session['is_master_mode'] = True
                request.session['client_phone'] = 'master'
                return redirect('portal:dashboard')

            record_auth_failure('master_ip', client_ip)
            record_auth_failure('master_acct', block_key)
            return render(request, 'portal/login.html', {
                'error': 'Неверный логин или пароль администратора. Проверьте данные и попробуйте снова.',
                'active_tab': 'master',
                'master_username': username,
            })

        # 3. Client authentication strictly via Phone + hashed PIN verification
        phone = request.POST.get('phone', '').strip()
        pin = request.POST.get('pin', '').strip()
        phone_key = _normalize_phone_key(phone) or phone
        acct_key = f'{client_ip}:{phone_key}'

        rate_ok = check_rate_limit('portal_client_login', client_ip, limit=20, window_seconds=900)
        if not rate_ok or is_auth_blocked('client_ip', client_ip, max_attempts=10) or is_auth_blocked('client_acct', acct_key, max_attempts=7):
            return render(request, 'portal/login.html', {
                'error': 'Слишком много неудачных попыток входа. Подождите 15 минут или свяжитесь с куратором.',
                'active_tab': 'login',
                'login_phone': phone,
            }, status=429)

        client = find_client_by_phone(phone)
        if client and client.check_pin(pin):
            clear_auth_failures('client_ip', client_ip)
            clear_auth_failures('client_acct', acct_key)
            request.session.cycle_key()
            request.session['client_phone'] = client.phone
            request.session['is_master_mode'] = False
            return redirect('portal:dashboard')

        record_auth_failure('client_ip', client_ip)
        record_auth_failure('client_acct', acct_key)
        return render(request, 'portal/login.html', {
            'error': 'Неверный номер телефона или ПИН-код. Если вы еще не регистрировались, откройте вкладку «Регистрация».',
            'active_tab': 'login',
            'login_phone': phone,
        })

    return render(request, 'portal/login.html', {'active_tab': active_tab})


def portal_register(request):
    """Регистрация нового заказчика / архитектурного партнера с фиксацией скидки."""
    if request.method == 'POST':
        if request.POST.get('website_check'):
            return redirect('portal:login')

        client_ip = get_client_ip(request)
        if not check_rate_limit('portal_register', client_ip, limit=8, window_seconds=900):
            return render(request, 'portal/login.html', {
                'reg_error': 'Превышен лимит регистраций с вашего адреса. Попробуйте позже.',
                'active_tab': 'register',
                'reg_data': request.POST,
            }, status=429)

        full_name = request.POST.get('full_name', '').strip()[:150]
        phone = request.POST.get('phone', '').strip()[:30]
        company = request.POST.get('company', '').strip()[:200]
        email = request.POST.get('email', '').strip()[:254]
        client_type = request.POST.get('client_type', 'architect').strip()
        pin = request.POST.get('pin', '').strip()
        pd_consent = str(request.POST.get('pd_consent', '')).strip().lower() in ('1', 'true', 'on', 'yes')
        marketing_consent = str(request.POST.get('marketing_consent', '')).strip().lower() in ('1', 'true', 'on', 'yes')

        if client_type not in dict(ClientAccount.CLIENT_TYPES):
            client_type = 'architect'

        if not pd_consent:
            return render(request, 'portal/login.html', {
                'reg_error': 'Для регистрации необходимо подтвердить согласие на обработку персональных данных.',
                'active_tab': 'register',
                'reg_data': request.POST,
            })

        if not full_name or not phone:
            return render(request, 'portal/login.html', {
                'reg_error': 'Пожалуйста, укажите имя контактного лица и номер телефона.',
                'active_tab': 'register',
                'reg_data': request.POST,
            })

        digits = re.sub(r'\D', '', phone)
        if len(digits) < 10 or len(digits) > 15 or len(set(digits)) <= 2:
            return render(request, 'portal/login.html', {
                'reg_error': 'Укажите корректный номер телефона (не менее 10 цифр).',
                'active_tab': 'register',
                'reg_data': request.POST,
            })

        if len(pin) < 4 or len(pin) > 12:
            return render(request, 'portal/login.html', {
                'reg_error': 'Придумайте ПИН-код длиной от 4 до 12 символов.',
                'active_tab': 'register',
                'reg_data': request.POST,
            })

        if email:
            try:
                validate_email(email)
            except ValidationError:
                return render(request, 'portal/login.html', {
                    'reg_error': 'Пожалуйста, укажите корректный адрес электронной почты.',
                    'active_tab': 'register',
                    'reg_data': request.POST,
                })

        # Prevent account takeover by denying auto-login on existing phone numbers
        existing_client = find_client_by_phone(phone)
        if existing_client:
            return render(request, 'portal/login.html', {
                'reg_error': 'Этот номер телефона уже зарегистрирован. Перейдите во вкладку «Вход заказчика» и введите ваш ПИН-код.',
                'active_tab': 'register',
                'reg_data': request.POST,
            })

        now = timezone.now()
        client = ClientAccount(
            full_name=full_name,
            phone=phone,
            company=company,
            email=email if email else None,
            client_type=client_type,
            pd_consent=True,
            marketing_consent=marketing_consent,
            consent_timestamp=now,
        )
        client.set_pin(pin)
        client.save()

        # Persist CRM lead without leaking the PIN code
        try:
            from leads.models import Lead
            from leads.services import send_lead_notifications
            lead = Lead.objects.create(
                name=full_name,
                company=company,
                phone=phone,
                email=email,
                source='portal_reg',
                object_type=f"Партнерский кабинет ({client.get_client_type_display()})",
                service_needed="Накопительная скидка: 5% на материалы со старта",
                message=f"Клиент зарегистрировался на сайте. Статус: {client.tier_name}. Контакт: {phone}",
                pd_consent=True,
                marketing_consent=marketing_consent,
                consent_timestamp=now,
            )
            send_lead_notifications(lead)
        except Exception:
            pass

        request.session.cycle_key()
        request.session['client_phone'] = client.phone
        request.session['is_master_mode'] = False
        request.session['just_registered'] = True
        return redirect('portal:dashboard')

    return render(request, 'portal/login.html', {'active_tab': 'register'})


def portal_dashboard(request):
    is_master, all_clients, client, is_demo = _resolve_portal_context(request)
    just_registered = request.session.pop('just_registered', False)
    portal_error = request.session.pop('portal_error', None)

    if request.method == 'POST':
        if not is_master:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('ajax'):
                return JsonResponse({'status': 'error', 'message': 'Доступ запрещен'}, status=403)
            return HttpResponseForbidden('Доступ запрещен')

        action = request.POST.get('action')

        if action == 'master_update_stage':
            stage_id = request.POST.get('stage_id')
            stage_status = request.POST.get('stage_status')
            if stage_status not in dict(ProjectStage.STATUS_CHOICES):
                return JsonResponse({'status': 'error', 'message': 'Недопустимый статус этапа'}, status=400)
            try:
                stage_qs = ProjectStage.objects.all()
                if client:
                    stage_qs = stage_qs.filter(project__client=client)
                stage = stage_qs.get(id=stage_id)
                stage.status = stage_status
                stage.save(update_fields=['status'])
                if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('ajax'):
                    return JsonResponse({'status': 'ok', 'stage_id': stage.id, 'new_status': stage.status, 'status_display': stage.get_status_display()})
            except ProjectStage.DoesNotExist:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('ajax'):
                    return JsonResponse({'status': 'error', 'message': 'Этап не найден'}, status=404)
            return redirect('portal:dashboard')

        elif action == 'master_add_photo':
            if client and client.projects.exists():
                proj = client.projects.first()
                photo_file = request.FILES.get('photo_file')
                caption = request.POST.get('caption', '').strip()[:255]
                stage_id = request.POST.get('stage_id')
                stage = ProjectStage.objects.filter(id=stage_id, project=proj).first() if stage_id else None
                if photo_file:
                    try:
                        validated_photo = validate_portal_image_upload(photo_file)
                        StageUpdatePhoto.objects.create(
                            project=proj,
                            stage=stage,
                            image=validated_photo,
                            caption=caption or 'Фотоотчет со стройки'
                        )
                    except ValidationError as exc:
                        request.session['portal_error'] = '; '.join(exc.messages)
            return redirect('portal:dashboard')

        elif action == 'master_update_progress':
            if client and client.projects.exists():
                proj = client.projects.first()
                try:
                    pct = int(request.POST.get('progress_percent', proj.progress_percent))
                    proj.progress_percent = max(0, min(100, pct))
                except (ValueError, TypeError):
                    pass
                new_status = request.POST.get('status')
                if new_status in dict(ProjectContract.STATUS_CHOICES):
                    proj.status = new_status
                try:
                    total = float(request.POST.get('total_amount', proj.total_amount))
                    if total >= 0:
                        proj.total_amount = total
                except (ValueError, TypeError):
                    pass
                try:
                    paid = float(request.POST.get('paid_amount', proj.paid_amount))
                    if paid >= 0:
                        proj.paid_amount = paid
                except (ValueError, TypeError):
                    pass
                proj.save()
            return redirect('portal:dashboard')

        elif action == 'master_add_stage':
            if client and client.projects.exists():
                proj = client.projects.first()
                title = request.POST.get('title', '').strip()[:200]
                desc = request.POST.get('description', '').strip()[:2000]
                date_lbl = request.POST.get('date_label', '').strip()[:100]
                status = request.POST.get('status', 'pending')
                if status not in dict(ProjectStage.STATUS_CHOICES):
                    status = 'pending'
                step_num = proj.stages.count() + 1
                try:
                    step_num = max(1, int(request.POST.get('step_number', step_num)))
                except (ValueError, TypeError):
                    pass
                if title:
                    ProjectStage.objects.create(
                        project=proj,
                        step_number=step_num,
                        title=title,
                        description=desc,
                        date_label=date_lbl,
                        status=status
                    )
            return redirect('portal:dashboard')

        elif action == 'master_add_document':
            if client and client.projects.exists():
                proj = client.projects.first()
                title = request.POST.get('title', '').strip()[:200]
                doc_type = request.POST.get('doc_type', 'estimate')
                if doc_type not in dict(ProjectDocument.DOC_TYPES):
                    doc_type = 'other'
                size_label = request.POST.get('size_label', '').strip()[:50]
                doc_file = request.FILES.get('doc_file')
                external_url = request.POST.get('external_url', '').strip() or None
                if external_url and not is_safe_http_url(external_url, allow_relative=False):
                    request.session['portal_error'] = 'Внешняя ссылка на документ должна начинаться с https:// или http://'
                    return redirect('portal:dashboard')
                if doc_file:
                    try:
                        validate_portal_document_upload(doc_file)
                    except ValidationError as exc:
                        request.session['portal_error'] = '; '.join(exc.messages)
                        return redirect('portal:dashboard')
                if title and (doc_file or external_url):
                    if doc_file and not size_label:
                        size_mb = doc_file.size / (1024 * 1024)
                        if size_mb < 1:
                            size_label = f"Файл, {max(1, int(doc_file.size / 1024))} КБ"
                        else:
                            size_label = f"Файл, {size_mb:.1f} МБ"
                    ProjectDocument.objects.create(
                        project=proj,
                        title=title,
                        doc_type=doc_type,
                        file=doc_file,
                        external_url=external_url,
                        size_label=size_label or 'Документ'
                    )
            return redirect('portal:dashboard')

        elif action == 'master_create_client':
            full_name = request.POST.get('full_name', '').strip()[:150]
            phone = request.POST.get('phone', '').strip()[:30]
            company = request.POST.get('company', '').strip()[:200]
            email = request.POST.get('email', '').strip()[:254] or None
            client_type = request.POST.get('client_type', 'architect')
            if client_type not in dict(ClientAccount.CLIENT_TYPES):
                client_type = 'architect'
            pin = request.POST.get('pin', '').strip()
            project_title = request.POST.get('project_title', '').strip()[:200]

            if full_name and phone:
                if len(pin) < 4:
                    request.session['portal_error'] = 'Укажите ПИН-код клиента (не менее 4 символов).'
                    return redirect('portal:dashboard')
                new_client = ClientAccount(
                    full_name=full_name,
                    phone=phone,
                    company=company,
                    email=email,
                    client_type=client_type,
                )
                new_client.set_pin(pin)
                new_client.save()
                if project_title:
                    proj = ProjectContract.objects.create(
                        client=new_client,
                        title=project_title,
                        contract_number=request.POST.get('contract_number', '').strip()[:50] or f"GB-{new_client.id:04d}",
                        address=request.POST.get('address', '').strip()[:255] or 'Москва',
                        total_area=request.POST.get('total_area', '200 м²').strip()[:50],
                        total_amount=request.POST.get('total_amount', 750000) or 750000,
                        paid_amount=request.POST.get('paid_amount', 375000) or 375000,
                        progress_percent=15,
                        lead_artisan='Александр Попыкин',
                        status='active',
                    )
                    starter_stages = [
                        (1, 'Выездной аудит и лазерный замер геометрии стен', 'Инженерное обследование плоскостей, оценка влажности основания.', 'completed', 'Завершен'),
                        (2, 'Колеровка и согласование авторских образцов (Sample Box)', 'Изготовление планшетов с фактурами для утверждения заказчиком.', 'in_progress', 'В процессе'),
                        (3, 'Подготовка основания и армирование', 'Нанесение грунтовки глубокого проникновения и адгезионного слоя.', 'pending', 'Ожидает начала'),
                        (4, 'Художественное нанесение фактурных слоев', 'Ручная формовка минеральной фактуры шпателем.', 'pending', 'Ожидает начала'),
                        (5, 'Финишная гидрофобизация, защитный лак и сдача', 'Нанесение защитного полиуретанового лака и подписание КС-2.', 'pending', 'Ожидает начала'),
                    ]
                    for num, st_title, st_desc, st_stat, st_date in starter_stages:
                        ProjectStage.objects.create(
                            project=proj,
                            step_number=num,
                            title=st_title,
                            description=st_desc,
                            status=st_stat,
                            date_label=st_date
                        )
                request.session['master_active_client_id'] = new_client.id
                return redirect('portal:dashboard')

        elif action == 'master_create_project':
            if client:
                title = request.POST.get('title', '').strip()[:200] or 'Новый премиальный интерьер'
                proj = ProjectContract.objects.create(
                    client=client,
                    title=title,
                    contract_number=request.POST.get('contract_number', '').strip()[:50] or f"GB-{client.id:04d}",
                    address=request.POST.get('address', '').strip()[:255] or 'Москва',
                    total_area=request.POST.get('total_area', '200 м²').strip()[:50],
                    total_amount=request.POST.get('total_amount', 800000) or 800000,
                    paid_amount=request.POST.get('paid_amount', 400000) or 400000,
                    progress_percent=10,
                    lead_artisan='Александр Попыкин',
                    status='active',
                )
                starter_stages = [
                    (1, 'Выездной аудит и лазерный замер геометрии стен', 'Инженерное обследование плоскостей, оценка влажности основания.', 'completed', 'Завершен'),
                    (2, 'Колеровка и согласование авторских образцов (Sample Box)', 'Изготовление планшетов с фактурами для утверждения заказчиком.', 'in_progress', 'В процессе'),
                    (3, 'Подготовка основания и армирование', 'Нанесение грунтовки глубокого проникновения и адгезионного слоя.', 'pending', 'Ожидает начала'),
                    (4, 'Художественное нанесение фактурных слоев', 'Ручная формовка минеральной фактуры шпателем.', 'pending', 'Ожидает начала'),
                    (5, 'Финишная гидрофобизация, защитный лак и сдача', 'Нанесение защитного полиуретанового лака и подписание КС-2.', 'pending', 'Ожидает начала'),
                ]
                for num, st_title, st_desc, st_stat, st_date in starter_stages:
                    ProjectStage.objects.create(
                        project=proj,
                        step_number=num,
                        title=st_title,
                        description=st_desc,
                        status=st_stat,
                        date_label=st_date
                    )
                return redirect('portal:dashboard')

    if is_demo or not client:
        demo_ctx = get_demo_context()
        demo_ctx['just_registered'] = just_registered
        return render(request, 'portal/dashboard.html', {
            'data': demo_ctx,
            'is_demo': True,
            'is_master': is_master,
            'all_clients': all_clients,
            'portal_error': portal_error,
        })

    tier_info = client.next_tier_info
    tier_data = {
        'code': client.tier_code,
        'name': client.tier_name,
        'client_type_display': client.get_client_type_display(),
        'discount_materials': client.discount_materials,
        'discount_works': client.discount_works,
        'completed_projects': client.total_projects_count,
        'current_project_number': client.total_projects_count + 1,
        'next_tier_label': tier_info['label'],
        'projects_needed': tier_info['projects_needed'],
        'progress_pct': tier_info['progress_pct'],
        'max_tier': tier_info['max_tier'],
    }

    project = client.projects.first()
    if not project:
        context = {
            'client': client,
            'tier': tier_data,
            'project': None,
            'stages': [],
            'photos': [],
            'documents': [],
            'is_demo': False,
            'has_active_project': False,
            'just_registered': just_registered,
            'is_master': is_master,
            'all_clients': all_clients,
        }
        return render(request, 'portal/dashboard.html', {
            'data': context,
            'is_demo': False,
            'is_master': is_master,
            'all_clients': all_clients,
            'portal_error': portal_error,
        })

    stages = project.stages.all().order_by('step_number')
    photos = project.photos.all()
    documents = project.documents.all()

    formatted_photos = []
    for ph in photos:
        if ph.image:
            display_url = reverse('portal:view_photo', args=[ph.id])
        elif ph.image_url and is_safe_http_url(ph.image_url):
            display_url = ph.image_url
        else:
            display_url = '/static/images/hero.jpg'
        formatted_photos.append({
            'caption': ph.caption,
            'display_url': display_url,
            'date': ph.created_at.strftime('%d.%m.%Y'),
        })

    formatted_docs = []
    for doc in documents:
        if doc.file:
            doc_url = reverse('portal:download_document', args=[doc.id])
        elif doc.external_url and is_safe_http_url(doc.external_url, allow_relative=False):
            doc_url = doc.external_url
        else:
            doc_url = '#'
        formatted_docs.append({
            'title': doc.title,
            'doc_type_display': doc.get_doc_type_display(),
            'size_label': doc.size_label,
            'url': doc_url,
        })

    context = {
        'client': client,
        'tier': tier_data,
        'project': project,
        'stages': stages,
        'photos': formatted_photos,
        'documents': formatted_docs,
        'is_demo': False,
        'has_active_project': True,
        'just_registered': just_registered,
        'is_master': is_master,
        'all_clients': all_clients,
    }
    return render(request, 'portal/dashboard.html', {
        'data': context,
        'is_demo': False,
        'is_master': is_master,
        'all_clients': all_clients,
        'portal_error': portal_error,
    })


def _serve_protected_portal_file(file_field, as_attachment=False, fallback_name='file'):
    """Streams client-owned portal media via X-Accel-Redirect in prod or FileResponse in debug."""
    if not file_field or not file_field.name:
        raise Http404('Файл не найден')
    rel_name = file_field.name.replace('\\', '/').lstrip('/')
    parts = [p for p in rel_name.split('/') if p]
    if '..' in parts or not rel_name.startswith('portal/'):
        raise Http404('Некорректный путь к файлу')
    filename = os.path.basename(rel_name) or fallback_name
    content_type, _ = mimetypes.guess_type(filename)
    if not settings.DEBUG:
        resp = HttpResponse(content_type=content_type or 'application/octet-stream')
        resp['X-Accel-Redirect'] = f'/protected-media/{rel_name}'
        resp['X-Content-Type-Options'] = 'nosniff'
        resp['Cache-Control'] = 'private, no-store'
        if as_attachment:
            resp['Content-Disposition'] = f"attachment; filename*=UTF-8''{quote(filename)}"
        return resp
    return FileResponse(file_field.open('rb'), as_attachment=as_attachment, filename=filename)


def portal_download_document(request, doc_id):
    """Downloads a client project document strictly after ownership or staff verification."""
    is_master = check_is_master(request)
    session_client = _get_session_client(request)
    if not is_master and not session_client:
        return HttpResponseForbidden('Доступ запрещен')
    doc = get_object_or_404(ProjectDocument.objects.select_related('project__client'), id=doc_id)
    if not is_master and doc.project.client_id != session_client.id:
        return HttpResponseForbidden('Доступ запрещен')
    return _serve_protected_portal_file(doc.file, as_attachment=True, fallback_name='document.pdf')


def portal_view_photo(request, photo_id):
    """Serves a client stage progress photo strictly after ownership or staff verification."""
    is_master = check_is_master(request)
    session_client = _get_session_client(request)
    if not is_master and not session_client:
        return HttpResponseForbidden('Доступ запрещен')
    photo = get_object_or_404(StageUpdatePhoto.objects.select_related('project__client'), id=photo_id)
    if not is_master and photo.project.client_id != session_client.id:
        return HttpResponseForbidden('Доступ запрещен')
    return _serve_protected_portal_file(photo.image, as_attachment=False, fallback_name='photo.jpg')


@require_POST
def portal_logout(request):
    django_logout(request)
    request.session.flush()
    return redirect('portal:login')


def portal_profile(request):
    """Страница персонального профиля клиента с детальным учетом всех пожеланий и техзадания."""
    is_master, all_clients, client, is_demo = _resolve_portal_context(request)

    MATERIAL_CHOICES = [
        ('microcement', 'Бесшовный микроцемент (Microcement)'),
        ('mineral_plaster', 'Минеральная фактурная штукатурка'),
        ('travertine', 'Парижский травертин и скальный рельеф'),
        ('basrelief', 'Скульптурные настенные барельефы'),
        ('gold_leaf', 'Сусальное золочение, поталь и патина'),
        ('mural', 'Авторская монументальная роспись стен'),
        ('venetian', 'Классическая венецианская штукатурка'),
        ('art_canvas', 'Картины и коллекционные арт-объекты Александра Попыкина'),
    ]

    SPACE_CHOICES = [
        ('living_rooms', 'Гостиные, холлы и мастер-спальни'),
        ('wet_zones', 'Мокрые зоны, ванные комнаты и SPA (100% гидроизоляция)'),
        ('commercial_horeca', 'Рестораны, бары, бутики и отели (высокая износостойкость)'),
        ('corporate_office', 'Представительские офисы и штаб-квартиры'),
        ('facades', 'Фасады, входные группы и террасы'),
        ('ceilings_accents', 'Сложные архитектурные потолки и купола'),
    ]

    SERVICE_CHOICES = [
        ('sample_box', 'Доставка фирменного кейса образцов с живыми выкрасами'),
        ('laser_audit', 'Выездной лазерный замер геометрии и аудит влажности стен'),
        ('art_fitting', 'Бесплатная примерка полотен Александра Попыкина в интерьере'),
        ('night_shifts', 'Возможность работы в ночные смены (для ТЦ и ресторанов)'),
        ('nda_signed', 'Строгий режим конфиденциальности объекта (NDA)'),
        ('edo_docs', 'Электронный документооборот (Диадок / КС-2 / КС-3 / НДС)'),
    ]

    allowed_materials = {k for k, _ in MATERIAL_CHOICES}
    allowed_spaces = {k for k, _ in SPACE_CHOICES}
    allowed_services = {k for k, _ in SERVICE_CHOICES}
    allowed_messengers = {'max', 'phone', 'email'}

    status_message = None
    status_type = 'success'

    if request.method == 'POST':
        action = request.POST.get('action', 'save_profile')

        if action == 'master_update_crm':
            if not is_master or not client:
                return HttpResponseForbidden('Доступ запрещен')
            custom_tier = request.POST.get('custom_tier', '')
            if custom_tier in dict(ClientAccount.TIER_CHOICES):
                client.custom_tier = custom_tier
            client.notes = request.POST.get('notes', '').strip()[:4000] or None
            client.save()
            status_message = 'Служебные параметры CRM и персональный уровень лояльности успешно сохранены.'
            status_type = 'success'
        elif is_demo or not client:
            status_message = 'В демонстрационном режиме изменения не сохраняются в базе данных. Зарегистрируйтесь в клубе, чтобы закрепить персональные условия.'
            status_type = 'info'
        else:
            if action == 'request_sample_box':
                try:
                    from leads.models import Lead
                    from leads.services import send_lead_notifications
                    lead = Lead.objects.create(
                        name=client.full_name,
                        company=client.company or '',
                        phone=client.phone,
                        email=client.email or '',
                        source='sample_box',
                        object_type=f"Заказ кейса образцов ({client.get_client_type_display()})",
                        service_needed="Кейс образцов по адресу из профиля",
                        message=f"Адрес доставки: {client.delivery_address or 'Уточнить у клиента'}. Связь через: {client.preferred_messenger}",
                        pd_consent=bool(client.pd_consent),
                        marketing_consent=bool(client.marketing_consent),
                        consent_timestamp=client.consent_timestamp,
                    )
                    send_lead_notifications(lead)
                    status_message = 'Заявка на кейс образцов принята! Образцы будут направлены по вашему адресу доставки.'
                except Exception:
                    status_message = 'Ошибка при создании заявки на образцы. Пожалуйста, свяжитесь с нами напрямую.'
                    status_type = 'error'

            elif action == 'request_art_fitting':
                try:
                    from leads.models import Lead
                    from leads.services import send_lead_notifications
                    lead = Lead.objects.create(
                        name=client.full_name,
                        company=client.company or '',
                        phone=client.phone,
                        email=client.email or '',
                        source='art_inquiry',
                        object_type=f"Примерка картин ({client.get_client_type_display()})",
                        service_needed="Бесплатная примерка картин в интерьере объекта",
                        message=f"Адрес объекта: {client.delivery_address or 'Уточнить'}. Пожелания: {client.client_wishes or 'Без примечаний'}",
                        pd_consent=bool(client.pd_consent),
                        marketing_consent=bool(client.marketing_consent),
                        consent_timestamp=client.consent_timestamp,
                    )
                    send_lead_notifications(lead)
                    status_message = 'Заявка на примерку картин принята! Куратор студии свяжется с вами для согласования удобного дня.'
                except Exception:
                    status_message = 'Ошибка при заказе примерки.'
                    status_type = 'error'

            elif action == 'request_laser_audit':
                try:
                    from leads.models import Lead
                    from leads.services import send_lead_notifications
                    lead = Lead.objects.create(
                        name=client.full_name,
                        company=client.company or '',
                        phone=client.phone,
                        email=client.email or '',
                        source='audit_form',
                        object_type=f"Выездной аудит стен ({client.get_client_type_display()})",
                        service_needed="Лазерный замер геометрии и аудит основания",
                        message=f"Адрес объекта: {client.delivery_address or 'Уточнить'}",
                        pd_consent=bool(client.pd_consent),
                        marketing_consent=bool(client.marketing_consent),
                        consent_timestamp=client.consent_timestamp,
                    )
                    send_lead_notifications(lead)
                    status_message = 'Заявка на выездной аудит стен принята! Технолог Александр Попыкин свяжется с вами для подтверждения времени визита.'
                except Exception:
                    status_message = 'Ошибка при заказе аудита.'
                    status_type = 'error'

            else:
                client.full_name = (request.POST.get('full_name') or client.full_name).strip()[:150] or client.full_name
                email_val = (request.POST.get('email') or '').strip()[:254]
                if email_val:
                    try:
                        validate_email(email_val)
                        client.email = email_val
                    except ValidationError:
                        status_message = 'Некорректный формат электронной почты.'
                        status_type = 'error'
                else:
                    client.email = None

                client.company = (request.POST.get('company') or '').strip()[:200] or None
                posted_type = request.POST.get('client_type', client.client_type)
                if posted_type in dict(ClientAccount.CLIENT_TYPES):
                    client.client_type = posted_type
                client.delivery_address = (request.POST.get('delivery_address') or '').strip()[:255] or None
                posted_msg = request.POST.get('preferred_messenger', client.preferred_messenger or 'max')
                if posted_msg in allowed_messengers:
                    client.preferred_messenger = posted_msg
                client.client_wishes = (request.POST.get('client_wishes') or '').strip()[:4000] or None

                pin = request.POST.get('pin', '').strip()
                if pin:
                    if 4 <= len(pin) <= 12:
                        client.set_pin(pin)
                    else:
                        status_message = 'Новый ПИН-код должен содержать от 4 до 12 символов.'
                        status_type = 'error'

                client.preferred_materials = [m for m in request.POST.getlist('preferred_materials') if m in allowed_materials]
                client.preferred_spaces = [s for s in request.POST.getlist('preferred_spaces') if s in allowed_spaces]
                client.service_options = [o for o in request.POST.getlist('service_options') if o in allowed_services]
                client.save()

                if status_type != 'error':
                    status_message = 'Все ваши индивидуальные пожелания, технические требования и реквизиты успешно сохранены в системе мастерской.'

    if is_demo or not client:
        demo_ctx = get_demo_context()
        profile_data = {
            'id': None,
            'full_name': demo_ctx['client']['full_name'],
            'phone': demo_ctx['client']['phone'],
            'company': demo_ctx['client']['company'],
            'email': demo_ctx['client']['email'],
            'client_type': 'architect',
            'client_type_display': 'Архитектурное бюро / Дизайн-студия',
            'delivery_address': 'Москва, Малый Козихинский пер., 12, офис 4',
            'preferred_messenger': 'max',
            'access_pin': '',
            'custom_tier': '',
            'notes': 'Партнерский статус подтвержден. Заказчику интересны фактуры травертина и микроцемента для пентхауса.',
            'preferred_materials': ['microcement', 'travertine', 'basrelief'],
            'preferred_spaces': ['living_rooms', 'wet_zones', 'commercial_horeca'],
            'service_options': ['sample_box', 'art_fitting', 'laser_audit', 'nda_signed'],
            'client_wishes': 'Интерьер в стиле современного теплого минимализма. Необходима бесшовная фактура стен в мастер-спальне и гостиной, устойчивая к влажной уборке. Также интересует подбор 2-3 коллекционных картин Александра Попыкина в гостиную зону.',
            'tier': demo_ctx['tier'],
            'project': demo_ctx['project'],
        }
    else:
        tier_info = client.next_tier_info
        profile_data = {
            'id': client.id,
            'full_name': client.full_name,
            'phone': client.phone,
            'company': client.company or '',
            'email': client.email or '',
            'client_type': client.client_type,
            'client_type_display': client.get_client_type_display(),
            'delivery_address': client.delivery_address or '',
            'preferred_messenger': 'max' if (client.preferred_messenger or 'max') == 'telegram' else (client.preferred_messenger or 'max'),
            'access_pin': '',
            'custom_tier': client.custom_tier,
            'notes': client.notes or '',
            'preferred_materials': client.preferred_materials or [],
            'preferred_spaces': client.preferred_spaces or [],
            'service_options': client.service_options or [],
            'client_wishes': client.client_wishes or '',
            'tier': {
                'code': client.tier_code,
                'name': client.tier_name,
                'discount_materials': client.discount_materials,
                'discount_works': client.discount_works,
                'completed_projects': client.total_projects_count,
                'next_tier_label': tier_info['label'],
                'projects_needed': tier_info['projects_needed'],
                'progress_pct': tier_info['progress_pct'],
                'max_tier': tier_info['max_tier'],
            },
            'project': client.projects.first(),
        }

    context = {
        'profile': profile_data,
        'client': client,
        'material_choices': MATERIAL_CHOICES,
        'space_choices': SPACE_CHOICES,
        'service_choices': SERVICE_CHOICES,
        'is_demo': is_demo,
        'is_master': is_master,
        'all_clients': all_clients,
        'status_message': status_message,
        'status_type': status_type,
    }
    return render(request, 'portal/profile.html', context)
