import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from leads.services import (
    _max_api_request,
    _max_target_params,
    discover_max_bot_targets,
    get_max_webhook_secret,
)


class Command(BaseCommand):
    help = 'Discovers MAX Bot chats/users, subscribes webhook, or sends a diagnostic message.'

    def add_arguments(self, parser):
        parser.add_argument('--discover', action='store_true', help='Inspect /me, /chats, and /updates to find MAX_CHAT_ID')
        parser.add_argument('--set-webhook', default='', help='Register HTTPS MAX webhook subscription URL')
        parser.add_argument('--test-send', default='', help='Send a test message to MAX_CHAT_ID (or override target)')

    def handle(self, *args, **options):
        token = (getattr(settings, 'MAX_BOT_TOKEN', '') or '').strip()
        if not token:
            raise CommandError('MAX_BOT_TOKEN is not configured.')

        if options['discover']:
            info = discover_max_bot_targets(token)
            self.stdout.write(json.dumps(info, ensure_ascii=False, indent=2))

        webhook_url = (options['set_webhook'] or '').strip()
        if webhook_url:
            secret = get_max_webhook_secret(token)
            res = _max_api_request(
                'POST',
                '/subscriptions',
                token=token,
                payload={
                    'url': webhook_url,
                    'secret': secret,
                    'update_types': ['message_created', 'bot_started'],
                },
                timeout=10.0,
            )
            self.stdout.write(f'MAX subscription result: {res}')

        test_target = (options['test_send'] or '').strip() or (getattr(settings, 'MAX_CHAT_ID', '') or '').strip()
        if options['test_send'] or (not options['discover'] and not webhook_url):
            if not test_target:
                raise CommandError('Specify --test-send TARGET or configure MAX_CHAT_ID.')
            for cid in [c.strip() for c in test_target.split(',') if c.strip()]:
                res = _max_api_request(
                    'POST',
                    '/messages',
                    token=token,
                    params=_max_target_params(cid),
                    payload={'text': 'Тестовая проверка доставки уведомлений сайта ЭКИПАЖ в MAX.'},
                    timeout=8.0,
                )
                self.stdout.write(f'MAX test send ({cid}): {bool(res)}')
