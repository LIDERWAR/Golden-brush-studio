import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from leads.models import Lead
from leads.services import (
    discover_max_bot_targets,
    get_max_webhook_secret,
    get_telegram_webhook_secret,
    send_lead_notifications,
    send_max_notification,
    send_telegram_notification,
    sync_telegram_bot_profile,
)
from main.models import HomePageConfig, WorkshopVideo
from main.security import is_safe_http_url, safe_json_dumps, sanitize_html
from materials.models import DecorativeMaterial, MaterialCategory
from portal.models import ClientAccount, ProjectContract, ProjectDocument
from projects.models import Project, ProjectCategory


class ComplianceAndPagesTests(TestCase):
    def setUp(self):
        cache.clear()
        HomePageConfig.get_solo()

    def test_public_and_legal_pages_render_with_valid_requisites(self):
        paths = [
            '/',
            '/projects/',
            '/materials/',
            '/gallery/',
            '/about/',
            '/partners/',
            '/contacts/',
            '/privacy/',
            '/consent/',
            '/marketing-consent/',
            '/offer/',
            '/portal/login/',
            '/robots.txt',
            '/sitemap.xml',
        ]
        for path in paths:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, msg=f'Failed on {path}')
            body = res.content.decode('utf-8')
            self.assertNotIn('fonts.googleapis.com', body)
            self.assertNotIn('cdnjs.cloudflare.com', body)
            self.assertNotIn('wa.me', body)
            self.assertNotIn('321774600123456', body)
            self.assertNotIn('772012345678', body)
            self.assertNotIn('Попыкина Н. В.', body)
            self.assertNotIn('Наталья Попыкина', body)

        home_html = self.client.get('/').content.decode('utf-8')
        self.assertIn('id="about"', home_html)
        self.assertIn('href="/about/" class="btn btn-primary">Подробнее</a>', home_html)
        self.assertIn('Искусство преображения пространства', home_html)
        self.assertIn('СТУДИЯ', home_html)
        self.assertIn('Авторская декоративная отделка для ресторанов и частных интерьеров', home_html)
        self.assertIn('Фактурные покрытия, роспись и барельефы. От образца до реализации на объекте', home_html)
        self.assertIn('href="/materials/?open=1"', home_html)
        self.assertIn('Декоративные покрытия, роспись стен и барельеф', home_html)
        self.assertEqual(home_html.count('class="direction-window-item"'), 1)
        self.assertIn('direction-photos-json', home_html)
        self.assertIn('+7 (903) 770-24-62', home_html)
        self.assertIn('+7 (911) 012-89-90', home_html)
        self.assertIn('href="tel:+79037702462"', home_html)
        self.assertIn('href="tel:+79110128990"', home_html)
        self.assertNotIn('href="+7', home_html)
        self.assertNotIn('890-44-22', home_html)
        self.assertNotIn('class="header-login-btn"', home_html)
        self.assertIn('drawer-link-account', home_html)

        journal_html = self.client.get('/journal/').content.decode('utf-8')
        self.assertNotIn('/#quiz', journal_html)
        self.assertIn('btn-open-contact', journal_html)

        about_html = self.client.get('/about/').content.decode('utf-8')
        self.assertIn('id="aboutPhotoWindow"', about_html)
        self.assertIn('Александр Попыкин', about_html)
        self.assertIn('Наталия Татаринцева', about_html)
        self.assertIn('ИП Попыкин Александр Алексеевич', home_html)
        self.assertIn('326237500208697', home_html)
        self.assertIn('230806579500', home_html)
        self.assertIn('Наталия Татаринцева', home_html)
        self.assertIn('id="cookieConsentBanner"', home_html)

        contacts_html = self.client.get('/contacts/').content.decode('utf-8')
        self.assertIn('name="pd_consent"', contacts_html)
        self.assertIn('name="marketing_consent"', contacts_html)
        self.assertNotIn('name="consent" required checked', contacts_html)

    def test_lead_endpoints_require_pd_consent_and_store_marketing_flag(self):
        endpoints = [
            ('/api/quiz-lead/', {'name': 'Иван', 'phone': '+7 (999) 123-45-67'}),
            ('/api/sample-box/', {'name': 'Иван', 'phone': '+7 (999) 123-45-67', 'address': 'Москва'}),
            ('/api/art-inquiry/', {'name': 'Иван', 'phone': '+7 (999) 123-45-67', 'artwork_title': 'Горизонт'}),
            ('/api/art-fitting/', {'name': 'Иван', 'phone': '+7 (999) 123-45-67'}),
            ('/api/calculator-lead/', {'name': 'Иван', 'phone': '+7 (999) 123-45-67', 'material': 'Микроцемент'}),
            ('/api/partner-inquiry/', {'name': 'Иван', 'phone': '+7 (999) 123-45-67'}),
            ('/api/paint-order/', {'name': 'Иван', 'phone': '+7 (999) 123-45-67'}),
        ]
        for url, payload in endpoints:
            bad_res = self.client.post(
                url,
                data=json.dumps(payload),
                content_type='application/json',
            )
            self.assertEqual(bad_res.status_code, 400, msg=f'{url} accepted missing pd_consent')

            ok_payload = dict(payload, pd_consent=True, marketing_consent=True)
            ok_res = self.client.post(
                url,
                data=json.dumps(ok_payload),
                content_type='application/json',
            )
            self.assertEqual(ok_res.status_code, 200, msg=f'{url} rejected valid payload')
            self.assertTrue(ok_res.json().get('success'))

        self.assertEqual(Lead.objects.filter(pd_consent=True, marketing_consent=True).count(), len(endpoints))

    def test_portal_register_requires_pd_consent_and_pin(self):
        bad_res = self.client.post('/portal/register/', {
            'full_name': 'Анна Тест',
            'phone': '+7 (916) 555-44-33',
        })
        self.assertEqual(bad_res.status_code, 200)
        self.assertEqual(ClientAccount.objects.count(), 0)

        ok_res = self.client.post('/portal/register/', {
            'full_name': 'Анна Тест',
            'phone': '+7 (916) 555-44-33',
            'pin': '7788',
            'pd_consent': '1',
            'marketing_consent': '1',
        })
        self.assertEqual(ok_res.status_code, 302)
        acc = ClientAccount.objects.get()
        self.assertTrue(acc.pd_consent)
        self.assertTrue(acc.marketing_consent)
        self.assertIsNotNone(acc.consent_timestamp)
        self.assertNotEqual(acc.access_pin, '7788')
        self.assertTrue(acc.check_pin('7788'))


class SecurityHardeningTests(TestCase):
    def setUp(self):
        cache.clear()
        HomePageConfig.get_solo()
        self.admin_user = User.objects.create_superuser('curator', 'curator@equipage-studio.ru', 'Str0ngPass!2026')
        self.client_a = ClientAccount(full_name='Клиент А', phone='+7 (916) 111-22-33')
        self.client_a.set_pin('9481')
        self.client_a.save()
        self.client_b = ClientAccount(full_name='Клиент Б', phone='+7 (916) 444-55-66')
        self.client_b.set_pin('5129')
        self.client_b.save()

        self.contract_a = ProjectContract.objects.create(client=self.client_a, title='Секретный объект А')
        self.doc_a = ProjectDocument.objects.create(
            project=self.contract_a,
            title='Договор А',
            file=SimpleUploadedFile('contract_a.pdf', b'%PDF-1.4 secret contract bytes', content_type='application/pdf'),
        )

    def tearDown(self):
        if self.doc_a.file and self.doc_a.file.storage.exists(self.doc_a.file.name):
            self.doc_a.file.delete(save=False)

    def test_hardcoded_backdoor_login_removed(self):
        for payload in [
            {'phone': '+7 (495) 890-44-22', 'pin': ''},
            {'phone': '+7 (985) 890-44-22', 'pin': '0000'},
            {'phone': '+7 (999) 000-11-22', 'pin': '2026'},
            {'phone': '+7 (999) 000-11-22', 'pin': 'admin2026'},
        ]:
            res = self.client.post('/portal/login/', payload)
            self.assertEqual(res.status_code, 200)
            self.assertFalse(res.wsgi_request.user.is_authenticated)
            self.assertNotIn('client_phone', self.client.session)

    def test_register_does_not_take_over_existing_account(self):
        res = self.client.post('/portal/register/', {
            'full_name': 'Посторонний',
            'phone': '+7 (916) 111-22-33',
            'pin': '9999',
            'pd_consent': '1',
        })
        self.assertEqual(res.status_code, 200)
        self.assertNotEqual(self.client.session.get('client_phone'), self.client_a.phone)
        self.assertEqual(ClientAccount.objects.count(), 2)

    def test_spoofed_master_session_cannot_access_master_actions(self):
        session = self.client.session
        session['is_master_mode'] = True
        session['client_phone'] = self.client_a.phone
        session.save()

        res = self.client.post('/portal/', {'action': 'master_create_project', 'title': 'Хак'})
        self.assertEqual(res.status_code, 403)
        res_prof = self.client.post('/portal/profile/', {'action': 'master_update_crm', 'notes': 'Хак'})
        self.assertEqual(res_prof.status_code, 403)

    def test_portal_document_download_enforces_ownership(self):
        doc_url = f'/portal/files/doc/{self.doc_a.id}/'
        # Unauthenticated blocked
        self.assertEqual(self.client.get(doc_url).status_code, 403)

        # Client B blocked from Client A document
        self.client.post('/portal/login/', {'phone': '+7 (916) 444-55-66', 'pin': '5129'})
        self.assertEqual(self.client.get(doc_url).status_code, 403)

        # Client A allowed: Nginx X-Accel-Redirect when DEBUG=False (prod/test default)
        self.client.post('/portal/login/', {'phone': '+7 (916) 111-22-33', 'pin': '9481'})
        ok_res = self.client.get(doc_url)
        self.assertEqual(ok_res.status_code, 200)
        self.assertTrue(ok_res.get('X-Accel-Redirect', '').startswith('/protected-media/portal/'))
        self.assertIn('attachment;', ok_res.get('Content-Disposition', ''))

        # Local DEBUG=True streams file directly via FileResponse
        with override_settings(DEBUG=True):
            debug_res = self.client.get(doc_url)
            self.assertEqual(debug_res.status_code, 200)
            self.assertIn(b'%PDF-1.4', b''.join(debug_res.streaming_content))

    def test_bruteforce_rate_limits_block_excess_attempts(self):
        for _ in range(7):
            res = self.client.post('/portal/login/', {'phone': '+7 (916) 111-22-33', 'pin': '0000'})
            self.assertEqual(res.status_code, 200)
        blocked_res = self.client.post('/portal/login/', {'phone': '+7 (916) 111-22-33', 'pin': '9481'})
        self.assertEqual(blocked_res.status_code, 429)

        cache.clear()
        for _ in range(12):
            self.client.post('/admin/login/', {'username': 'nobody', 'password': 'wrong'})
        admin_blocked = self.client.post('/admin/login/', {'username': 'nobody', 'password': 'wrong'})
        self.assertEqual(admin_blocked.status_code, 429)

    def test_logout_requires_post(self):
        self.assertEqual(self.client.get('/portal/logout/').status_code, 405)
        self.assertEqual(self.client.post('/portal/logout/').status_code, 302)

    def test_pin_is_hashed_and_not_rendered_in_profile(self):
        self.client.post('/portal/login/', {'phone': '+7 (916) 111-22-33', 'pin': '9481'})
        html = self.client.get('/portal/profile/').content.decode('utf-8')
        self.assertNotIn('9481', html)
        self.assertNotIn(self.client_a.access_pin, html)

    @override_settings(TELEGRAM_BOT_TOKEN='dummy-token', TELEGRAM_CHAT_ID='12345', TELEGRAM_PUSH_ENABLED=True)
    @patch('leads.services.requests.post')
    def test_telegram_notification_escapes_html(self, mock_post):
        mock_post.return_value = SimpleNamespace(status_code=200, text='ok')
        lead = Lead.objects.create(
            name='<a href="https://evil.test">Clicker</a>',
            phone='+7 (999) 111-22-33',
            message='<script>alert(1)</script> & текст',
            pd_consent=True,
        )
        self.assertTrue(send_telegram_notification(lead))
        sent_text = mock_post.call_args.kwargs['json']['text']
        self.assertNotIn('<script>', sent_text)
        self.assertNotIn('<a href="https://evil.test">', sent_text)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt; &amp; текст', sent_text)

    def test_xss_helpers_and_api_error_hiding(self):
        self.assertNotIn('</script>', safe_json_dumps({'x': '</script><img onerror=alert(1)>'}))
        cleaned = sanitize_html('<p>Текст</p><script>alert(1)</script><a href="javascript:alert(1)" onclick="x()">Клик</a><a href="https://equipage-studio.ru/">Ок</a>')
        self.assertIn('<p>Текст</p>', cleaned)
        self.assertNotIn('<script>', cleaned)
        self.assertNotIn('javascript:', cleaned)
        self.assertNotIn('onclick', cleaned)
        self.assertIn('href="https://equipage-studio.ru/"', cleaned)

        self.assertFalse(is_safe_http_url('javascript:alert(1)'))
        self.assertFalse(is_safe_http_url('//evil.test/x.js'))
        self.assertTrue(is_safe_http_url('/media/test.jpg'))

        bad_json = self.client.post('/api/quiz-lead/', data='{broken json', content_type='application/json')
        self.assertEqual(bad_json.status_code, 400)
        self.assertNotIn('Expecting property name', bad_json.json().get('error', ''))

    def test_materials_direction_filtering_and_project_case_cta(self):
        cat_plaster = MaterialCategory.objects.create(name='Штукатурки', slug='plasters')
        cat_mural = MaterialCategory.objects.create(name='Роспись', slug='murals')
        cat_relief = MaterialCategory.objects.create(name='Барельеф', slug='reliefs')
        DecorativeMaterial.objects.create(
            name='Травертин Classic',
            slug='travertin-classic',
            category=cat_plaster,
            image_url='/static/images/mat_mineral_plaster.jpg',
        )
        DecorativeMaterial.objects.create(
            name='Микроцемент Loft',
            slug='microcement-loft',
            category=cat_plaster,
            image_url='/static/images/mat_microcement.jpg',
        )
        DecorativeMaterial.objects.create(
            name='Фреска Нева',
            slug='freska-neva',
            category=cat_mural,
            image_url='/static/images/mat_mural.jpg',
        )
        DecorativeMaterial.objects.create(
            name='Рельеф Скала',
            slug='relief-skala',
            category=cat_relief,
            image_url='/static/images/mat_basrelief.jpg',
        )

        home_res = self.client.get('/')
        self.assertEqual(home_res.status_code, 200)
        home_body = home_res.content.decode('utf-8')
        self.assertIn('/static/images/mat_microcement.jpg', home_body)
        self.assertIn('direction-slide-counter', home_body)

        all_materials_res = self.client.get('/materials/')
        self.assertEqual(all_materials_res.status_code, 200)
        all_materials_html = all_materials_res.content.decode('utf-8')
        self.assertIn('id="matShowcaseFrame"', all_materials_html)
        self.assertNotIn('direction-filter-tabs', all_materials_html)
        self.assertNotIn('direction-tab', all_materials_html)
        self.assertNotIn('Все работы', all_materials_html)

        coatings_res = self.client.get('/materials/?category=coatings')
        self.assertEqual(coatings_res.status_code, 200)
        coatings_html = coatings_res.content.decode('utf-8')
        self.assertIn('Травертин Classic', coatings_html)
        self.assertNotIn('Фреска Нева', coatings_html)

        murals_res = self.client.get('/materials/?category=murals')
        self.assertEqual(murals_res.status_code, 200)
        murals_html = murals_res.content.decode('utf-8')
        self.assertIn('Фреска Нева', murals_html)
        self.assertNotIn('Рельеф Скала', murals_html)

        reliefs_res = self.client.get('/materials/?category=reliefs')
        self.assertEqual(reliefs_res.status_code, 200)
        self.assertIn('Рельеф Скала', reliefs_res.content.decode('utf-8'))

        # Verify single combined material matching page heading does not duplicate heading 3 times
        DecorativeMaterial.objects.all().delete()
        DecorativeMaterial.objects.create(
            name='декоративные покрытия, роспись стен и барельеф',
            slug='combined-test',
            category=cat_plaster,
            image_url='/static/images/mat_mineral_plaster.jpg',
        )
        mat_all_html = self.client.get('/materials/').content.decode('utf-8')
        import re
        showcase_chunk = mat_all_html.split('projects-compact-header')[1].split('id="unifiedMaterialsData"')[0]
        visible_text = re.sub(r'<[^>]+>', ' ', showcase_chunk).lower()
        self.assertIn('галерея работ', visible_text)
        self.assertEqual(
            visible_text.count('декоративные покрытия, роспись стен и барельеф'),
            1,
            msg='Visible /materials/ showcase section should render heading only once in H1',
        )

        proj_cat = ProjectCategory.objects.create(name='HoReCa', slug='horeca')
        proj = Project.objects.create(
            title='Coyote Ugly',
            slug='coyote-ugly-test',
            category=proj_cat,
            year=2025,
            short_description='Тестовый проект',
            scope_of_work='Авторские рельефные покрытия; Художественная роспись',
        )
        proj_html = self.client.get(proj.get_absolute_url()).content.decode('utf-8')
        self.assertNotIn('/#quiz', proj_html)
        self.assertIn('btn-open-contact', proj_html)
        self.assertIn('data-zoom-trigger="detail"', proj_html)

    @override_settings(
        TELEGRAM_BOT_TOKEN='dummy-token',
        TELEGRAM_CHAT_ID='12345,67890',
        TELEGRAM_PUSH_ENABLED=True,
        MAX_BOT_TOKEN='max-secret',
        MAX_CHAT_ID='max-chat-1',
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        LEAD_NOTIFY_EMAIL='welcome@equipage-studio.ru',
    )
    @patch('leads.services.requests.post')
    def test_telegram_and_max_notifications_dispatch(self, mock_post):
        mock_post.return_value = SimpleNamespace(status_code=200, text='ok')
        lead = Lead.objects.create(
            name='Тест Заявка',
            phone='+7 (903) 770-24-62',
            object_type='Ресторан',
            message='Тестовое сообщение',
            pd_consent=True,
        )
        res = send_lead_notifications(lead)
        self.assertTrue(res['telegram'])
        self.assertTrue(res['max'])
        self.assertTrue(res['email'])
        # 2 Telegram chats + 1 MAX chat = 3 POST requests
        self.assertEqual(mock_post.call_count, 3)
        max_calls = [c for c in mock_post.call_args_list if 'platform-api2.max.ru' in c.args[0]]
        self.assertEqual(len(max_calls), 1)
        self.assertIn('Тест Заявка', max_calls[0].kwargs['json']['text'])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('+7 (903) 770-24-62', mail.outbox[0].body)
        self.assertTrue(send_max_notification(lead))

        with override_settings(TELEGRAM_PUSH_ENABLED=False, TELEGRAM_PROXY_URL='', TELEGRAM_API_BASE='https://api.telegram.org'):
            mock_post.reset_mock()
            from leads.services import send_telegram_notification
            self.assertFalse(send_telegram_notification(lead))
            self.assertEqual(mock_post.call_count, 0)

    def test_og_share_logo_and_configured_contacts(self):
        import re
        self.assertTrue(os.path.exists('static/images/og-share-logo.png'))
        home_html = self.client.get('/').content.decode('utf-8')
        self.assertIn('og-share-logo.png?v=20261214', home_html)
        self.assertIn('https://max.ru/u/f9LHodD0cOLaDq-ow2F8oduNRm83RLoDjbmd2XozxrO6i5RoXtw_JuDcwuY', home_html)
        self.assertIn('Позвонить', home_html)
        for forbidden in ('t.me', 'telegram', 'телеграм'):
            self.assertNotIn(forbidden, home_html.lower())

        fonts_html = self.client.get('/fonts/').content.decode('utf-8')
        self.assertNotIn('+7 (926) 357-37-33', fonts_html)
        for forbidden in ('t.me', 'telegram', 'телеграм'):
            self.assertNotIn(forbidden, fonts_html.lower())

        # Ensure schema.org JSON-LD in base.html parses cleanly without Telegram
        ld_match = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', home_html, re.S)
        self.assertIsNotNone(ld_match)
        ld_data = json.loads(ld_match.group(1))
        org = ld_data['@graph'][0]
        self.assertEqual(org['sameAs'], ['https://max.ru/u/f9LHodD0cOLaDq-ow2F8oduNRm83RLoDjbmd2XozxrO6i5RoXtw_JuDcwuY'])
        self.assertEqual(len(org['contactPoint']), 2)

        for route in ('/contacts/', '/partners/', '/gallery/', '/materials/', '/about/', '/projects/', '/portal/', '/portal/profile/', '/portal/login/'):
            page_html = self.client.get(route).content.decode('utf-8')
            self.assertIn('https://max.ru/u/f9LHodD0cOLaDq-ow2F8oduNRm83RLoDjbmd2XozxrO6i5RoXtw_JuDcwuY', page_html, msg=route)
            self.assertIn('href="tel:+79037702462"', page_html, msg=route)
            for forbidden in ('t.me', 'telegram', 'телеграм'):
                self.assertNotIn(forbidden, page_html.lower(), msg=f'{forbidden} found on {route}')

        contacts_html = self.client.get('/contacts/').content.decode('utf-8')
        self.assertIn('href="tel:+79110128990"', contacts_html)
        partners_html = self.client.get('/partners/').content.decode('utf-8')
        self.assertIn('href="tel:+79110128990"', partners_html)

    @override_settings(TELEGRAM_BOT_TOKEN='bot-secret-token', TELEGRAM_CHAT_ID='-100999888777')
    @patch('leads.services.requests.post')
    def test_telegram_webhook_security_and_dialog_forwarding(self, mock_post):
        mock_post.return_value = SimpleNamespace(status_code=200, text='{"ok":true}', json=lambda: {'ok': True})
        secret = get_telegram_webhook_secret('bot-secret-token')

        # Spoofed/missing secret rejected
        bad_res = self.client.post(
            '/api/telegram/webhook/',
            data=json.dumps({'update_id': 1}),
            content_type='application/json',
        )
        self.assertEqual(bad_res.status_code, 403)

        # /start greeting returned directly via official Telegram webhook response JSON
        start_res = self.client.post(
            '/api/telegram/webhook/',
            data=json.dumps({
                'update_id': 2,
                'message': {
                    'message_id': 10,
                    'chat': {'id': 555001, 'type': 'private'},
                    'from': {'id': 555001, 'is_bot': False, 'first_name': 'Анна'},
                    'text': '/start',
                },
            }),
            content_type='application/json',
            HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
        )
        self.assertEqual(start_res.status_code, 200)
        start_json = start_res.json()
        self.assertEqual(start_json.get('method'), 'sendMessage')
        self.assertEqual(start_json.get('chat_id'), 555001)
        self.assertEqual(mock_post.call_count, 0)

        # Visitor sends shared phone contact -> saved to CRM, forwarded to studio group, ack via webhook JSON
        mock_post.reset_mock()
        msg_res = self.client.post(
            '/api/telegram/webhook/',
            data=json.dumps({
                'update_id': 3,
                'message': {
                    'message_id': 11,
                    'chat': {'id': 555001, 'type': 'private'},
                    'from': {'id': 555001, 'is_bot': False, 'first_name': 'Анна', 'username': 'anna_arch'},
                    'text': 'Нужен микроцемент 89037702462',
                    'contact': {'phone_number': '+79037702462', 'first_name': 'Анна'},
                },
            }),
            content_type='application/json',
            HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
        )
        self.assertEqual(msg_res.status_code, 200)
        msg_json = msg_res.json()
        self.assertEqual(msg_json.get('method'), 'sendMessage')
        self.assertEqual(msg_json.get('chat_id'), 555001)
        self.assertTrue(Lead.objects.filter(phone='+7 (903) 770-24-62', name='Анна').exists())
        self.assertEqual(mock_post.call_count, 1)
        group_payload = mock_post.call_args_list[0].kwargs['json']
        self.assertEqual(group_payload['chat_id'], '-100999888777')
        self.assertIn('#tg_555001', group_payload['text'])
        self.assertIn('@anna_arch', group_payload['text'])

        # Manager replies in group -> relayed back to visitor via webhook JSON
        mock_post.reset_mock()
        reply_res = self.client.post(
            '/api/telegram/webhook/',
            data=json.dumps({
                'update_id': 4,
                'message': {
                    'message_id': 20,
                    'chat': {'id': -100999888777, 'type': 'group'},
                    'from': {'id': 999, 'is_bot': False, 'first_name': 'Наталия'},
                    'text': 'Здравствуйте! Сейчас перезвоним вам.',
                    'reply_to_message': {
                        'message_id': 12,
                        'text': 'Клиент #tg_555001',
                    },
                },
            }),
            content_type='application/json',
            HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
        )
        self.assertEqual(reply_res.status_code, 200)
        reply_json = reply_res.json()
        self.assertEqual(reply_json.get('method'), 'sendMessage')
        self.assertEqual(reply_json.get('chat_id'), 555001)
        self.assertIn('Сейчас перезвоним вам', reply_json.get('text', ''))
        self.assertEqual(mock_post.call_count, 0)

        # /contacts, /services and /site menu commands
        for cmd, expected_url in [
            ('/contacts', 'https://max.ru/u/f9LHodD0cOLaDq-ow2F8oduNRm83RLoDjbmd2XozxrO6i5RoXtw_JuDcwuY'),
            ('/services@equipage_studio_bot', 'https://equipage-studio.ru/materials/'),
            ('/site', 'https://equipage-studio.ru/'),
        ]:
            mock_post.reset_mock()
            cmd_res = self.client.post(
                '/api/telegram/webhook/',
                data=json.dumps({
                    'update_id': 5,
                    'message': {
                        'message_id': 25,
                        'chat': {'id': 555001, 'type': 'private'},
                        'from': {'id': 555001, 'is_bot': False, 'first_name': 'Анна'},
                        'text': cmd,
                    },
                }),
                content_type='application/json',
                HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
            )
            self.assertEqual(cmd_res.status_code, 200)
            cmd_json = cmd_res.json()
            self.assertEqual(cmd_json.get('method'), 'sendMessage')
            kb = cmd_json['reply_markup']['inline_keyboard']
            flat_urls = [btn.get('url') for row in kb for btn in row]
            self.assertIn(expected_url, flat_urls)
            self.assertEqual(mock_post.call_count, 0)

    @override_settings(
        TELEGRAM_BOT_TOKEN='bot-secret-token',
        TELEGRAM_API_BASE='https://tg-relay.example.com/',
        TELEGRAM_PROXY_URL='http://127.0.0.1:8888',
    )
    @patch('leads.services.requests.post')
    def test_telegram_api_base_proxy_and_profile_sync(self, mock_post):
        mock_post.return_value = SimpleNamespace(status_code=200, text='{"ok":true}', json=lambda: {'ok': True})
        res = sync_telegram_bot_profile()
        self.assertEqual(len(res), 4)
        self.assertTrue(all(res.values()))
        first_url = mock_post.call_args_list[0].args[0]
        self.assertTrue(first_url.startswith('https://tg-relay.example.com/bot'))
        self.assertEqual(
            mock_post.call_args_list[0].kwargs['proxies'],
            {'http': 'http://127.0.0.1:8888', 'https': 'http://127.0.0.1:8888'},
        )

    def test_no_auto_advance_slide_intervals_in_projects_and_gallery_and_4s_directions(self):
        with open('static/js/main.js', encoding='utf-8') as f:
            js_code = f.read()
        with open('templates/gallery.html', encoding='utf-8') as f:
            gallery_html = f.read()
        with open('templates/projects_list.html', encoding='utf-8') as f:
            projects_html = f.read()
        with open('templates/materials/list.html', encoding='utf-8') as f:
            materials_html = f.read()

        self.assertNotIn('setInterval(scrollNext', js_code)
        self.assertNotIn('setInterval(() => updateCardDisplay', gallery_html)
        self.assertNotIn('autoSlideMs', projects_html)
        self.assertIn('autoSlideMs: 4000', materials_html)
        self.assertIn('cycleAllPhotos: true', materials_html)
        self.assertIn('initDirectionSliders', js_code)
        self.assertIn(', 4000);', js_code)
        self.assertIn('initPhotoZoomLightbox', js_code)
        for bad_promise in ('10 минут', '15 минут', '30 минут'):
            self.assertNotIn(bad_promise, js_code)

        contacts_html = self.client.get('/contacts/').content.decode('utf-8')
        self.assertIn('в кратчайшие сроки', contacts_html)
        self.assertNotIn('30 минут', contacts_html)

        fit_res = self.client.post(
            '/api/art-fitting/',
            data=json.dumps({'name': 'Тест', 'phone': '+79037702462', 'pd_consent': True}),
            content_type='application/json',
        )
        self.assertEqual(fit_res.status_code, 200)
        fit_msg = fit_res.json().get('message', '')
        self.assertIn('в кратчайшие сроки', fit_msg)
        self.assertNotIn('15 минут', fit_msg)

    @override_settings(MAX_BOT_TOKEN='max-secret-token', MAX_API_BASE='https://platform-api2.max.ru')
    @patch('leads.services.requests.request')
    def test_max_discovery_and_webhook_security(self, mock_req):
        mock_req.side_effect = [
            SimpleNamespace(status_code=200, text='{}', json=lambda: {'user_id': 99, 'name': 'EquipageBot'}),
            SimpleNamespace(status_code=200, text='{}', json=lambda: {'chats': [{'chat_id': -1001, 'title': 'Team', 'type': 'chat'}]}),
            SimpleNamespace(status_code=200, text='{}', json=lambda: {'updates': [{'message': {'sender': {'user_id': 555, 'name': 'Sasha'}, 'recipient': {'chat_id': -1001}}}]}),
            SimpleNamespace(status_code=200, text='{}', json=lambda: {'ok': True}),
        ]
        discovered = discover_max_bot_targets()
        self.assertTrue(discovered['ok'])
        self.assertEqual(discovered['chats'][0]['chat_id'], '-1001')
        self.assertEqual(discovered['users'][0]['target'], 'user:555')

        secret = get_max_webhook_secret('max-secret-token')
        self.assertEqual(
            self.client.post('/api/max/webhook/', data='{}', content_type='application/json').status_code,
            403,
        )
        ok_res = self.client.post(
            '/api/max/webhook/',
            data=json.dumps({'message': {'body': {'text': '/id'}, 'sender': {'user_id': 555}, 'recipient': {'chat_id': -1001}}}),
            content_type='application/json',
            HTTP_X_MAX_BOT_API_SECRET=secret,
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertEqual(ok_res.json()['handled'], 'id')
        self.assertEqual(ok_res.json()['chat_id'], '-1001')

    def test_process_video_window_dual_slots_and_no_play_overlay(self):
        cfg = HomePageConfig.get_solo()
        WorkshopVideo.objects.create(home_config=cfg, title='Нанесение фактуры', video_url='/media/clip1.mp4', order=1, is_active=True)
        WorkshopVideo.objects.create(home_config=cfg, title='Финишное покрытие', video_url='/media/clip2.mp4', order=2, is_active=True)

        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.content.decode('utf-8')
        process_block = html.split('id="process"')[1].split('</section>')[0]
        media_window_html = process_block.split('class="process-text-col"')[0]

        self.assertIn('id="processMediaWindow"', media_window_html)
        self.assertIn('has-videos', media_window_html)
        self.assertIn('id="processPreviewVideoA"', media_window_html)
        self.assertIn('id="processPreviewVideoB"', media_window_html)
        self.assertIn('id="processVideoPrev"', media_window_html)
        self.assertIn('id="processVideoNext"', media_window_html)
        self.assertIn('id="processVideoCounter"', media_window_html)
        self.assertNotIn('btnPlayProcessVideo', process_block)
        self.assertNotIn('btn-play-video', process_block)
        self.assertNotIn('process-overlay', process_block)
        self.assertNotIn('fa-play', process_block)
        self.assertNotIn('fresco_texture.jpg', media_window_html)

        WorkshopVideo.objects.all().delete()
        empty_window = self.client.get('/').content.decode('utf-8').split('id="process"')[1].split('class="process-text-col"')[0]
        self.assertIn('fresco_texture.jpg', empty_window)
