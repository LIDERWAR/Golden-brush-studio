import json
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from leads.models import Lead
from leads.services import send_telegram_notification
from main.models import HomePageConfig
from main.security import is_safe_http_url, safe_json_dumps, sanitize_html
from portal.models import ClientAccount, ProjectContract, ProjectDocument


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

    @override_settings(TELEGRAM_BOT_TOKEN='dummy-token', TELEGRAM_CHAT_ID='12345')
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
