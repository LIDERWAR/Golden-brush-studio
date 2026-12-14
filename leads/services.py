import logging
from html import escape

import requests
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def _build_lead_summary_lines(lead):
    """Builds plain-text and HTML lines for Telegram and MAX notifications."""
    source_title = str(lead.get_source_display() if hasattr(lead, 'get_source_display') else lead.source or '')
    name = str(lead.name or '')
    phone = str(lead.phone or '')
    company = str(lead.company or '')
    email = str(lead.email or '')
    clean_phone = ''.join(ch for ch in phone if ch.isdigit() or ch == '+')

    marketing_status = 'Да' if getattr(lead, 'marketing_consent', False) else 'Нет'
    pd_status = 'Да' if getattr(lead, 'pd_consent', False) else 'Не зафиксировано'
    created_str = lead.created_at.strftime('%d.%m.%Y в %H:%M') if lead.created_at else 'Только что'

    html_lines = [
        '🏛 <b>НОВАЯ ЗАЯВКА: ЭКИПАЖ СТУДИЯ</b>',
        '────────────────────',
        f'👤 <b>Клиент:</b> {escape(name)}',
    ]
    plain_lines = [
        'НОВАЯ ЗАЯВКА: ЭКИПАЖ СТУДИЯ',
        '────────────────────',
        f'Клиент: {name}',
    ]

    if company:
        html_lines.append(f'🏢 <b>Компания:</b> {escape(company)}')
        plain_lines.append(f'Компания: {company}')

    html_lines.append(f'📞 <b>Телефон:</b> <a href="tel:{escape(clean_phone)}">{escape(phone)}</a>')
    plain_lines.append(f'Телефон: {phone}')

    if email:
        html_lines.append(f'📧 <b>Email:</b> {escape(email)}')
        plain_lines.append(f'Email: {email}')

    if lead.object_type or lead.area_range:
        obj_val = str(lead.object_type or 'Не указан')
        area_val = str(lead.area_range or 'Не указана')
        html_lines.extend([
            '',
            '📐 <b>Параметры объекта:</b>',
            f'• <b>Тип:</b> {escape(obj_val)}',
            f'• <b>Площадь:</b> {escape(area_val)}',
        ])
        plain_lines.extend([
            '',
            'Параметры объекта:',
            f'• Тип: {obj_val}',
            f'• Площадь: {area_val}',
        ])
        if lead.service_needed:
            html_lines.append(f'• <b>Направление / услуга:</b> {escape(str(lead.service_needed))}')
            plain_lines.append(f'• Направление / услуга: {lead.service_needed}')
        if lead.timeline:
            html_lines.append(f'• <b>Сроки:</b> {escape(str(lead.timeline))}')
            plain_lines.append(f'• Сроки: {lead.timeline}')
        if lead.estimated_cost:
            html_lines.append(f'• 💰 <b>Ориентировочная смета:</b> <b>{escape(str(lead.estimated_cost))}</b>')
            plain_lines.append(f'• Ориентировочная смета: {lead.estimated_cost}')

    if lead.message:
        html_lines.extend(['', f'📝 <b>Детали / ТЗ:</b>\n<i>{escape(str(lead.message))}</i>'])
        plain_lines.extend(['', f'Детали / ТЗ:\n{lead.message}'])

    html_lines.extend([
        '────────────────────',
        f'📍 <b>Источник:</b> {escape(source_title)}',
        f'✅ <b>Согласие на ПДн (152-ФЗ):</b> {pd_status}',
        f'📣 <b>Согласие на рассылку (38-ФЗ):</b> {marketing_status}',
        f'⏱ <b>Время:</b> {created_str}',
    ])
    plain_lines.extend([
        '────────────────────',
        f'Источник: {source_title}',
        f'Согласие на ПДн (152-ФЗ): {pd_status}',
        f'Согласие на рассылку (38-ФЗ): {marketing_status}',
        f'Время: {created_str}',
    ])

    return '\n'.join(html_lines), '\n'.join(plain_lines)


def send_telegram_notification(lead) -> bool:
    """
    Отправляет мгновенное структурированное уведомление в Telegram о новой заявке.
    Поддерживает отправку в один или несколько chat_id (через запятую).
    """
    token = (getattr(settings, 'TELEGRAM_BOT_TOKEN', '') or '').strip()
    chat_ids_raw = (getattr(settings, 'TELEGRAM_CHAT_ID', '') or '').strip()

    if not token or not chat_ids_raw:
        logger.warning(
            'Telegram Bot Token или Chat ID не настроены. '
            'Заявка ID #%s сохранена в CRM, но пуш в Telegram пропущен.',
            lead.id,
        )
        return False

    message_html, _ = _build_lead_summary_lines(lead)
    url = f'https://api.telegram.org/bot{token}/sendMessage'
    chat_ids = [cid.strip() for cid in chat_ids_raw.split(',') if cid.strip()]
    any_ok = False

    for chat_id in chat_ids:
        try:
            response = requests.post(
                url,
                json={
                    'chat_id': chat_id,
                    'text': message_html,
                    'parse_mode': 'HTML',
                    'disable_web_page_preview': True,
                },
                timeout=5.0,
            )
            if response.status_code == 200:
                logger.info('Уведомление по лиду #%s отправлено в Telegram (%s).', lead.id, chat_id)
                any_ok = True
            else:
                logger.error('Ошибка Telegram API (%s) для %s: %s', response.status_code, chat_id, response.text)
        except Exception as exc:
            logger.error('Сбой соединения с Telegram API при отправке лида #%s: %s', lead.id, exc)

    return any_ok


def send_max_notification(lead) -> bool:
    """
    Отправляет уведомление о заявке через Bot API мессенджера MAX (platform-api.max.ru),
    если заданы MAX_BOT_TOKEN и MAX_CHAT_ID.
    """
    token = (getattr(settings, 'MAX_BOT_TOKEN', '') or '').strip()
    chat_ids_raw = (getattr(settings, 'MAX_CHAT_ID', '') or '').strip()
    if not token or not chat_ids_raw:
        return False

    _, plain_text = _build_lead_summary_lines(lead)
    any_ok = False
    headers = {'Authorization': token, 'Content-Type': 'application/json'}

    for chat_id in [cid.strip() for cid in chat_ids_raw.split(',') if cid.strip()]:
        try:
            params = {'user_id': chat_id} if chat_id.startswith('user:') else {'chat_id': chat_id}
            if chat_id.startswith('user:'):
                params['user_id'] = chat_id.split(':', 1)[1]
            response = requests.post(
                'https://platform-api.max.ru/messages',
                params=params,
                headers=headers,
                json={'text': plain_text},
                timeout=5.0,
            )
            if 200 <= response.status_code < 300:
                logger.info('Уведомление по лиду #%s отправлено в MAX (%s).', lead.id, chat_id)
                any_ok = True
            else:
                logger.error('Ошибка MAX Bot API (%s): %s', response.status_code, response.text)
        except Exception as exc:
            logger.error('Сбой соединения с MAX Bot API при отправке лида #%s: %s', lead.id, exc)

    return any_ok


def send_email_notification(lead) -> bool:
    """
    Отправляет резервное уведомление о заявке на email (LEAD_NOTIFY_EMAIL),
    если задан SMTP-сервер (EMAIL_HOST) или кастомный backend для тестов.
    """
    recipients_raw = (getattr(settings, 'LEAD_NOTIFY_EMAIL', '') or '').strip()
    email_host = (getattr(settings, 'EMAIL_HOST', '') or '').strip()
    email_backend = getattr(settings, 'EMAIL_BACKEND', '') or ''
    is_test_backend = 'locmem' in email_backend or 'dummy' in email_backend
    if not recipients_raw or (not email_host and not is_test_backend):
        return False

    recipients = [addr.strip() for addr in recipients_raw.split(',') if addr.strip()]
    if not recipients:
        return False

    html_body, plain_body = _build_lead_summary_lines(lead)
    subject = f'Новая заявка с сайта ЭКИПАЖ: {lead.name or "Клиент"} ({lead.phone or "без телефона"})'
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@equipage-studio.ru')

    try:
        sent_count = send_mail(
            subject=subject[:180],
            message=plain_body,
            from_email=from_email,
            recipient_list=recipients,
            html_message=html_body.replace('\n', '<br>\n'),
            fail_silently=False,
        )
        if sent_count > 0:
            logger.info('Email-уведомление по лиду #%s отправлено на %s.', lead.id, ', '.join(recipients))
            return True
    except Exception as exc:
        logger.error('Ошибка отправки Email по лиду #%s: %s', lead.id, exc)
    return False


def send_lead_notifications(lead) -> dict:
    """Dispatches new lead notifications to configured messenger and email channels."""
    results = {
        'telegram': send_telegram_notification(lead),
        'max': send_max_notification(lead),
        'email': send_email_notification(lead),
    }
    if not any(results.values()):
        logger.warning(
            'Ни один канал уведомлений (Telegram/MAX/Email) не доставил лид #%s. Проверьте .env.',
            lead.id,
        )
    return results
