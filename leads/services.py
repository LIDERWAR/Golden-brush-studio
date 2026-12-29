import hashlib
import logging
import re
from html import escape

import requests
from django.conf import settings
from django.core.mail import send_mail

from main.security import normalize_phone_number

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


TELEGRAM_BOT_SHORT_DESC = (
    'Мастерская «ЭКИПАЖ» (с 2011 г.): декоративные покрытия, роспись, барельеф и связь со студией.'
)
TELEGRAM_BOT_DESCRIPTION = (
    'Мастерская «ЭКИПАЖ» (Equipage Studio) — художественно-декоративные работы под ключ с 2011 года.\n\n'
    'Что умеет бот:\n'
    '• Передаёт вопросы, описание объекта и номер телефона руководителям студии\n'
    '• Показывает прямые телефоны, чат MAX и разделы сайта\n'
    '• Доставляет в команду заявки с equipage-studio.ru\n\n'
    'Телефоны: +7 (903) 770-24-62, +7 (911) 012-89-90\n'
    'MAX: https://max.ru/u/f9LHodD0cOLaDq-ow2F8oduNRm83RLoDjbmd2XozxrO6i5RoXtw_JuDcwuY\n'
    'Сайт: https://equipage-studio.ru/\n\n'
    'Нажмите «Начать» (/start) внизу.'
)
TELEGRAM_BOT_COMMANDS = [
    {'command': 'start', 'description': 'Начать диалог и передать контакты'},
    {'command': 'contacts', 'description': 'Телефоны, MAX и график работы'},
    {'command': 'services', 'description': 'Покрытия, проекты и арт-галерея'},
    {'command': 'site', 'description': 'Перейти на сайт equipage-studio.ru'},
]
DEFAULT_MAX_JOIN_URL = 'https://max.ru/u/f9LHodD0cOLaDq-ow2F8oduNRm83RLoDjbmd2XozxrO6i5RoXtw_JuDcwuY'

_TELEGRAM_COMMAND_SPECS = {
    '/start': {
        'handled': 'start',
        'text': (
            'Здравствуйте! Вы на связи с мастерской художественно-декоративных работ «ЭКИПАЖ».\n\n'
            'Опишите ваш объект или вопрос прямо здесь, либо отправьте номер телефона кнопкой ниже — '
            'обращение сразу поступит руководителям студии Наталии Татаринцевой и Александру Попыкину.\n\n'
            'Быстрые команды:\n'
            '/contacts — телефоны, MAX и почта\n'
            '/services — проекты, покрытия и галерея\n'
            '/site — перейти на сайт\n\n'
            'Политика ПДн: https://equipage-studio.ru/privacy/'
        ),
        'reply_markup': {
            'keyboard': [[{'text': 'Отправить номер телефона', 'request_contact': True}]],
            'resize_keyboard': True,
            'one_time_keyboard': True,
        },
    },
    '/contacts': {
        'handled': 'contacts',
        'parse_mode': 'HTML',
        'text': (
            '<b>Контакты мастерской «ЭКИПАЖ»</b>\n'
            '────────────────────\n'
            '👤 <b>Куратор проектов:</b> Наталия Татаринцева\n'
            '📞 <b>Телефоны:</b>\n'
            '• +7 (903) 770-24-62\n'
            '• +7 (911) 012-89-90\n'
            '📧 <b>Email:</b> welcome@equipage-studio.ru\n'
            '🕒 <b>График:</b> Ежедневно 10:00–19:00 (МСК)\n'
            '📍 <b>Локация:</b> Москва и выезд по всей России'
        ),
        'reply_markup': {
            'inline_keyboard': [
                [{'text': 'Открыть чат в MAX', 'url': DEFAULT_MAX_JOIN_URL}],
                [{'text': 'Контакты на сайте', 'url': 'https://equipage-studio.ru/contacts/'}],
            ],
        },
    },
    '/services': {
        'handled': 'services',
        'parse_mode': 'HTML',
        'text': (
            '<b>Направления и разделы студии «ЭКИПАЖ»</b>\n'
            '────────────────────\n'
            '• Реализация коммерческих и частных объектов под ключ\n'
            '• Декоративные покрытия, роспись стен и барельеф\n'
            '• Реставрация архитектурного декора и позолоты\n'
            '• Арт-галерея и примерка работ Александра Попыкина'
        ),
        'reply_markup': {
            'inline_keyboard': [
                [
                    {'text': 'Наши проекты', 'url': 'https://equipage-studio.ru/projects/'},
                    {'text': 'Покрытия и роспись', 'url': 'https://equipage-studio.ru/materials/'},
                ],
                [
                    {'text': 'Арт-галерея', 'url': 'https://equipage-studio.ru/gallery/'},
                    {'text': 'Партнёрам', 'url': 'https://equipage-studio.ru/partners/'},
                ],
            ],
        },
    },
    '/site': {
        'handled': 'site',
        'parse_mode': 'HTML',
        'text': (
            '<b>Официальный сайт мастерской «ЭКИПАЖ»</b>\n'
            'Портфолио, каталог фактур, история команды и личный кабинет заказчика.'
        ),
        'reply_markup': {
            'inline_keyboard': [
                [{'text': 'Открыть equipage-studio.ru', 'url': 'https://equipage-studio.ru/'}],
                [{'text': 'О мастерской', 'url': 'https://equipage-studio.ru/about/'}],
            ],
        },
    },
}


def _post_telegram_method(token: str, method: str, payload: dict, timeout: float = 5.0):
    """Calls a Telegram Bot API method (respecting TELEGRAM_API_BASE / TELEGRAM_PROXY_URL) and returns JSON on HTTP 200."""
    api_base = (getattr(settings, 'TELEGRAM_API_BASE', '') or 'https://api.telegram.org').strip().rstrip('/')
    proxy_url = (getattr(settings, 'TELEGRAM_PROXY_URL', '') or '').strip()
    url = f'{api_base}/bot{token}/{method}'
    req_kwargs = {'json': payload, 'timeout': timeout}
    if proxy_url:
        req_kwargs['proxies'] = {'http': proxy_url, 'https': proxy_url}
    response = requests.post(url, **req_kwargs)
    if response.status_code == 200:
        try:
            return response.json()
        except Exception:
            return {'ok': True}
    logger.error('Ошибка Telegram API %s (%s): %s', method, response.status_code, response.text)
    return None


def sync_telegram_bot_profile(token: str = '') -> dict:
    """Syncs bot descriptions, command list and menu button via Telegram Bot API."""
    tok = (token or getattr(settings, 'TELEGRAM_BOT_TOKEN', '') or '').strip()
    if not tok:
        return {}
    calls = [
        ('setMyShortDescription', {'short_description': TELEGRAM_BOT_SHORT_DESC}),
        ('setMyDescription', {'description': TELEGRAM_BOT_DESCRIPTION}),
        ('setMyCommands', {'commands': TELEGRAM_BOT_COMMANDS}),
        ('setChatMenuButton', {'menu_button': {'type': 'commands'}}),
    ]
    return {method: bool(_post_telegram_method(tok, method, body, timeout=10.0)) for method, body in calls}


def get_telegram_webhook_secret(token: str = '') -> str:
    """Derives deterministic webhook secret header token from configured TELEGRAM_BOT_TOKEN."""
    tok = (token or getattr(settings, 'TELEGRAM_BOT_TOKEN', '') or '').strip()
    if not tok:
        return ''
    return hashlib.sha256(f'equipage-tg-webhook:{tok}'.encode('utf-8')).hexdigest()[:48]


def send_telegram_notification(lead) -> bool:
    """
    Отправляет мгновенное структурированное уведомление в Telegram о новой заявке.
    Поддерживает отправку в один или несколько chat_id (через запятую).
    """
    token = (getattr(settings, 'TELEGRAM_BOT_TOKEN', '') or '').strip()
    chat_ids_raw = (getattr(settings, 'TELEGRAM_CHAT_ID', '') or '').strip()
    api_base = (getattr(settings, 'TELEGRAM_API_BASE', '') or 'https://api.telegram.org').strip().rstrip('/')
    proxy_url = (getattr(settings, 'TELEGRAM_PROXY_URL', '') or '').strip()
    push_enabled = bool(getattr(settings, 'TELEGRAM_PUSH_ENABLED', False))
    has_custom_transport = bool(proxy_url or api_base != 'https://api.telegram.org')

    if not push_enabled and not has_custom_transport:
        logger.info(
            'Серверный пуш в Telegram отключен (нет relay/proxy). '
            'Заявка ID #%s сохранена в CRM; клиент переходит к прямой отправке.',
            lead.id,
        )
        return False

    if not token or not chat_ids_raw:
        logger.warning(
            'Telegram Bot Token или Chat ID не настроены. '
            'Заявка ID #%s сохранена в CRM, но пуш в Telegram пропущен.',
            lead.id,
        )
        return False

    message_html, _ = _build_lead_summary_lines(lead)
    chat_ids = [cid.strip() for cid in chat_ids_raw.split(',') if cid.strip()]
    any_ok = False

    for chat_id in chat_ids:
        try:
            res = _post_telegram_method(
                token,
                'sendMessage',
                {
                    'chat_id': chat_id,
                    'text': message_html,
                    'parse_mode': 'HTML',
                    'disable_web_page_preview': True,
                },
            )
            if res is not None:
                logger.info('Уведомление по лиду #%s отправлено в Telegram (%s).', lead.id, chat_id)
                any_ok = True
        except Exception as exc:
            logger.error('Сбой соединения с Telegram API при отправке лида #%s: %s', lead.id, exc)

    return any_ok


def _dispatch_telegram_reply(token: str, method: str, payload: dict, via_webhook: bool, handled_tag: str) -> dict:
    """Returns webhook JSON method payload directly or executes Bot API POST immediately in polling mode."""
    if via_webhook:
        return {'handled': handled_tag, 'webhook_reply': {'method': method, **payload}}
    try:
        res = _post_telegram_method(token, method, payload)
        if res is None and handled_tag == 'manager_reply':
            return {'handled': 'reply_failed'}
    except Exception as exc:
        logger.error('Ошибка отправки %s через Telegram API: %s', handled_tag, exc)
        if handled_tag == 'manager_reply':
            return {'handled': 'reply_failed'}
    return {'handled': handled_tag}


def handle_telegram_webhook_update(update: dict, via_webhook: bool = False) -> dict:
    """
    Handles incoming updates for @equipage_studio_bot:
    - Commands (/start, /contacts, /services, /site) reply immediately (via webhook JSON when via_webhook=True).
    - Visitor private messages/contacts are saved in CRM, forwarded to TELEGRAM_CHAT_ID (when reachable), and acked.
    - Group replies to bot notifications tagged #tg_<chat_id> are relayed back to that visitor.
    """
    token = (getattr(settings, 'TELEGRAM_BOT_TOKEN', '') or '').strip()
    chat_ids_raw = (getattr(settings, 'TELEGRAM_CHAT_ID', '') or '').strip()
    if not token or not isinstance(update, dict):
        return {'handled': 'ignored'}

    message = update.get('message') or {}
    if not message:
        return {'handled': 'ignored'}

    chat = message.get('chat') or {}
    chat_id = chat.get('id')
    chat_type = (chat.get('type') or '').strip()
    from_user = message.get('from') or {}
    if not chat_id or from_user.get('is_bot'):
        return {'handled': 'ignored'}

    admin_chat_ids = [cid.strip() for cid in chat_ids_raw.split(',') if cid.strip()]
    text = (message.get('text') or message.get('caption') or '').strip()

    # 1. Manager reply inside configured admin group relayed back to visitor
    if str(chat_id) in admin_chat_ids:
        reply_msg = message.get('reply_to_message') or {}
        reply_source_text = (reply_msg.get('text') or reply_msg.get('caption') or '').strip()
        match = re.search(r'#tg_(\d+)', reply_source_text)
        if match and text:
            target_chat_id = int(match.group(1))
            return _dispatch_telegram_reply(
                token,
                'sendMessage',
                {
                    'chat_id': target_chat_id,
                    'text': f'Ответ студии «ЭКИПАЖ»:\n\n{text}',
                },
                via_webhook=via_webhook,
                handled_tag='manager_reply',
            )
        return {'handled': 'ignored'}

    if chat_type != 'private':
        return {'handled': 'ignored'}

    # 2. Private visitor commands with @equipage_studio_bot
    cmd_token = text.split()[0].split('@')[0].lower() if text.startswith('/') else ''
    if cmd_token in _TELEGRAM_COMMAND_SPECS:
        spec = _TELEGRAM_COMMAND_SPECS[cmd_token]
        msg_payload = {
            'chat_id': chat_id,
            'text': spec['text'],
            'disable_web_page_preview': True,
            'reply_markup': spec['reply_markup'],
        }
        if spec.get('parse_mode'):
            msg_payload['parse_mode'] = spec['parse_mode']
        return _dispatch_telegram_reply(
            token,
            'sendMessage',
            msg_payload,
            via_webhook=via_webhook,
            handled_tag=spec['handled'],
        )

    # 3. Visitor sent inquiry or shared phone number
    first_name = (from_user.get('first_name') or '').strip()
    last_name = (from_user.get('last_name') or '').strip()
    full_name = ' '.join(p for p in (first_name, last_name) if p).strip() or 'Клиент Telegram'
    username = (from_user.get('username') or '').strip()
    user_id = from_user.get('id') or chat_id

    contact_obj = message.get('contact') or {}
    raw_phone = str(contact_obj.get('phone_number') or '').strip()
    if not raw_phone and text:
        phone_match = re.search(r'(?:\+7|7|8)?[\s\-\(\)]*(?:\d[\s\-\(\)]*){10,11}', text)
        if phone_match:
            raw_phone = phone_match.group(0).strip()

    has_phone, formatted_phone, _ = normalize_phone_number(raw_phone) if raw_phone else (False, None, None)

    saved_lead = None
    if has_phone and formatted_phone:
        lead_phone = formatted_phone[:50]
    elif username:
        lead_phone = f'tg:@{username}'[:50]
    else:
        lead_phone = f'tg:id:{user_id}'[:50]

    try:
        from leads.models import Lead
        saved_lead = Lead.objects.create(
            name=full_name[:150],
            phone=lead_phone,
            source='quick_call',
            object_type='Обращение через Telegram-бота',
            message=(text or 'Контакт передан через @equipage_studio_bot')[:4000],
            manager_notes=f'Telegram ID: {user_id}' + (f' (@{username})' if username else ''),
            pd_consent=True,
        )
    except Exception as exc:
        logger.error('Не удалось сохранить лид из Telegram-бота (%s): %s', chat_id, exc)

    user_link = f'<a href="tg://user?id={escape(str(user_id))}">{escape(full_name)}</a>'
    if username:
        user_link += f' (@{escape(username)})'

    lines = [
        '💬 <b>ОБРАЩЕНИЕ В TELEGRAM-БОТА (@equipage_studio_bot)</b>',
        '────────────────────',
        f'👤 <b>Клиент:</b> {user_link}',
    ]
    if has_phone and formatted_phone:
        clean_tel = ''.join(ch for ch in formatted_phone if ch.isdigit() or ch == '+')
        lines.append(f'📞 <b>Телефон:</b> <a href="tel:{escape(clean_tel)}">{escape(formatted_phone)}</a>')
    if text:
        lines.extend(['📝 <b>Сообщение:</b>', f'<i>{escape(text[:2000])}</i>'])
    elif contact_obj:
        lines.append('📝 <i>Клиент отправил свой контактный номер.</i>')
    else:
        lines.append('📎 <i>Клиент отправил медиафайл (переслан ниже).</i>')
    lines.extend([
        '────────────────────',
        '↩️ <i>Ответьте (Reply) на это сообщение, чтобы бот переслал ваш ответ клиенту.</i>',
        f'#tg_{chat_id}',
    ])
    alert_html = '\n'.join(lines)

    has_media = any(message.get(k) for k in ('photo', 'document', 'voice', 'audio', 'video', 'video_note'))
    has_custom_transport = bool(
        (getattr(settings, 'TELEGRAM_PROXY_URL', '') or '').strip()
        or (getattr(settings, 'TELEGRAM_API_BASE', '') or 'https://api.telegram.org').strip().rstrip('/') != 'https://api.telegram.org'
    )
    forward_timeout = 5.0 if (not via_webhook or has_custom_transport) else 1.5
    admin_sent_ok = False
    for admin_cid in admin_chat_ids:
        try:
            fwd_res = _post_telegram_method(
                token,
                'sendMessage',
                {
                    'chat_id': admin_cid,
                    'text': alert_html,
                    'parse_mode': 'HTML',
                    'disable_web_page_preview': True,
                },
                timeout=forward_timeout,
            )
            if fwd_res is not None:
                admin_sent_ok = True
            if has_media and message.get('message_id') and fwd_res is not None:
                _post_telegram_method(
                    token,
                    'forwardMessage',
                    {
                        'chat_id': admin_cid,
                        'from_chat_id': chat_id,
                        'message_id': message['message_id'],
                    },
                    timeout=forward_timeout,
                )
        except Exception as exc:
            logger.error('Ошибка пересылки обращения из бота в %s: %s', admin_cid, exc)

    if not admin_sent_ok and saved_lead is not None:
        send_max_notification(saved_lead)
        send_email_notification(saved_lead)

    ack_payload = {
        'chat_id': chat_id,
        'text': (
            'Спасибо! Ваше сообщение принято в мастерскую «ЭКИПАЖ».\n\n'
            'Для быстрой связи с Наталией Татаринцевой и Александром Попыкиным:\n'
            '• +7 (903) 770-24-62\n'
            '• +7 (911) 012-89-90\n'
            '• MAX: https://max.ru/u/f9LHodD0cOLaDq-ow2F8oduNRm83RLoDjbmd2XozxrO6i5RoXtw_JuDcwuY\n\n'
            'Меню команд: /contacts • /services • /site'
        ),
        'disable_web_page_preview': True,
    }
    if contact_obj:
        ack_payload['reply_markup'] = {'remove_keyboard': True}
    return _dispatch_telegram_reply(
        token,
        'sendMessage',
        ack_payload,
        via_webhook=via_webhook,
        handled_tag='client_message',
    )


def _get_max_api_base() -> str:
    return (getattr(settings, 'MAX_API_BASE', '') or 'https://platform-api2.max.ru').strip().rstrip('/')


def _max_target_params(target_id: str) -> dict:
    clean = str(target_id or '').strip()
    if clean.startswith('user:'):
        return {'user_id': clean.split(':', 1)[1].strip()}
    return {'chat_id': clean}


def _max_api_request(method: str, endpoint: str, token: str = '', params: dict = None, payload: dict = None, timeout: float = 5.0):
    tok = (token or getattr(settings, 'MAX_BOT_TOKEN', '') or '').strip()
    if not tok:
        return None
    url = f'{_get_max_api_base()}/{endpoint.lstrip("/")}'
    headers = {'Authorization': tok, 'Content-Type': 'application/json'}
    response = requests.request(method, url, params=params, json=payload, headers=headers, timeout=timeout)
    if 200 <= response.status_code < 300:
        try:
            return response.json()
        except Exception:
            return {'ok': True}
    logger.error('Ошибка MAX Bot API %s %s (%s): %s', method, endpoint, response.status_code, response.text)
    return None


def get_max_webhook_secret(token: str = '') -> str:
    """Derives deterministic webhook secret header token from configured MAX_BOT_TOKEN."""
    tok = (token or getattr(settings, 'MAX_BOT_TOKEN', '') or '').strip()
    if not tok:
        return ''
    return hashlib.sha256(f'equipage-max-webhook:{tok}'.encode('utf-8')).hexdigest()[:48]


def discover_max_bot_targets(token: str = '') -> dict:
    """Queries MAX Bot API (/me, /chats, /updates) to find active chat_id and user_id targets."""
    tok = (token or getattr(settings, 'MAX_BOT_TOKEN', '') or '').strip()
    if not tok:
        return {'ok': False, 'error': 'MAX_BOT_TOKEN is not configured.'}

    me_data = _max_api_request('GET', '/me', token=tok, timeout=8.0)
    chats_data = _max_api_request('GET', '/chats', token=tok, timeout=8.0)
    updates_data = _max_api_request('GET', '/updates', token=tok, timeout=8.0)

    chats = []
    for ch in (chats_data or {}).get('chats', []) or []:
        cid = ch.get('chat_id')
        if cid is not None:
            chats.append({'chat_id': str(cid), 'title': ch.get('title', ''), 'type': ch.get('type', '')})

    users = []
    seen_users = set()
    for upd in (updates_data or {}).get('updates', []) or []:
        msg = upd.get('message') or {}
        sender = msg.get('sender') or upd.get('user') or {}
        uid = sender.get('user_id')
        if uid is not None and str(uid) not in seen_users:
            seen_users.add(str(uid))
            users.append({
                'target': f'user:{uid}',
                'name': sender.get('name', ''),
                'username': sender.get('username', ''),
            })
        rec = msg.get('recipient') or {}
        rcid = rec.get('chat_id')
        if rcid is not None and all(c['chat_id'] != str(rcid) for c in chats):
            chats.append({'chat_id': str(rcid), 'title': 'From recent update', 'type': rec.get('chat_type', '')})

    return {'ok': True, 'me': me_data, 'chats': chats, 'users': users}


def handle_max_webhook_update(update: dict) -> dict:
    """Processes MAX Bot API webhook updates (/start, /id, and incoming studio inquiries)."""
    if not isinstance(update, dict):
        return {'handled': 'ignored'}

    token = (getattr(settings, 'MAX_BOT_TOKEN', '') or '').strip()
    if not token:
        return {'handled': 'no_token'}

    msg = update.get('message') or {}
    body = msg.get('body') or {}
    text = (body.get('text') or '').strip()
    sender = msg.get('sender') or update.get('user') or {}
    user_id = sender.get('user_id')
    recipient = msg.get('recipient') or {}
    chat_id = recipient.get('chat_id') or update.get('chat_id')
    reply_target = str(chat_id) if chat_id is not None else (f'user:{user_id}' if user_id is not None else '')

    cmd = text.split()[0].lower() if text.startswith('/') else ''
    if cmd in ('/id', '/chatid'):
        if reply_target:
            _max_api_request(
                'POST',
                '/messages',
                token=token,
                params=_max_target_params(reply_target),
                payload={'text': f'MAX target ID для .env:\nchat_id={chat_id}\nuser_target=user:{user_id}'},
            )
        return {'handled': 'id', 'chat_id': str(chat_id or ''), 'user_id': str(user_id or '')}

    if cmd == '/start' or update.get('update_type') == 'bot_started':
        if reply_target:
            _max_api_request(
                'POST',
                '/messages',
                token=token,
                params=_max_target_params(reply_target),
                payload={
                    'text': (
                        'Здравствуйте! Это бот уведомлений и связи студии «ЭКИПАЖ».\n'
                        f'Ваш идентификатор для настроек: user:{user_id}'
                    )
                },
            )
        return {'handled': 'start'}

    return {'handled': 'ignored'}


def send_max_notification(lead) -> bool:
    """
    Отправляет уведомление о заявке через Bot API мессенджера MAX (platform-api2.max.ru),
    если заданы MAX_BOT_TOKEN и MAX_CHAT_ID.
    """
    token = (getattr(settings, 'MAX_BOT_TOKEN', '') or '').strip()
    chat_ids_raw = (getattr(settings, 'MAX_CHAT_ID', '') or '').strip()
    if not token or not chat_ids_raw:
        return False

    _, plain_text = _build_lead_summary_lines(lead)
    any_ok = False
    headers = {'Authorization': token, 'Content-Type': 'application/json'}
    messages_url = f'{_get_max_api_base()}/messages'

    for chat_id in [cid.strip() for cid in chat_ids_raw.split(',') if cid.strip()]:
        try:
            params = _max_target_params(chat_id)
            response = requests.post(
                messages_url,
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
    from_email = (getattr(settings, 'DEFAULT_FROM_EMAIL', '') or getattr(settings, 'EMAIL_HOST_USER', '') or 'welcome@equipage-studio.ru').strip()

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
