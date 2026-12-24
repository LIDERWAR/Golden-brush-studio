import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from leads.services import (
    _post_telegram_method,
    get_telegram_webhook_secret,
    handle_telegram_webhook_update,
    sync_telegram_bot_profile,
)


class Command(BaseCommand):
    help = 'Syncs @equipage_studio_bot profile, manages webhook, or polls Bot API updates.'

    def add_arguments(self, parser):
        parser.add_argument('--sync-profile', action='store_true', help='Update description, commands and menu button')
        parser.add_argument('--set-webhook', default='', help='Register HTTPS webhook URL with secret_token')
        parser.add_argument('--poll', action='store_true', help='Run long-polling update loop using getUpdates')
        parser.add_argument('--timeout', type=int, default=25, help='Long-polling timeout in seconds')

    def handle(self, *args, **options):
        token = (getattr(settings, 'TELEGRAM_BOT_TOKEN', '') or '').strip()
        if not token:
            raise CommandError('TELEGRAM_BOT_TOKEN is not configured.')

        if options['sync_profile']:
            res = sync_telegram_bot_profile(token)
            self.stdout.write(f'Profile sync result: {res}')

        webhook_url = (options['set_webhook'] or '').strip()
        if webhook_url:
            secret = get_telegram_webhook_secret(token)
            res = _post_telegram_method(
                token,
                'setWebhook',
                {'url': webhook_url, 'secret_token': secret, 'allowed_updates': ['message']},
                timeout=10.0,
            )
            self.stdout.write(f'setWebhook result: {res}')

        if options['poll']:
            self.stdout.write('Starting Telegram bot polling...')
            offset = None
            poll_timeout = max(5, min(50, int(options['timeout'])))
            while True:
                try:
                    data = _post_telegram_method(
                        token,
                        'getUpdates',
                        {'offset': offset, 'timeout': poll_timeout, 'allowed_updates': ['message']},
                        timeout=float(poll_timeout + 10),
                    )
                    if data and data.get('ok'):
                        for upd in data.get('result') or []:
                            handle_telegram_webhook_update(upd)
                            offset = upd['update_id'] + 1
                except KeyboardInterrupt:
                    self.stdout.write('Stopped Telegram bot polling.')
                    break
                except Exception as exc:
                    self.stderr.write(f'Polling error: {exc}')
                    time.sleep(3)
