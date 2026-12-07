import json
from django.test import TestCase
from leads.models import Lead
from main.models import HomePageConfig
from portal.models import ClientAccount


class ComplianceAndPagesTests(TestCase):
    def setUp(self):
        HomePageConfig.get_solo()

    def test_public_and_legal_pages_render_with_valid_requisites(self):
        paths = [
            '/',
            '/projects/',
            '/materials/',
            '/gallery/',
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
        self.assertIn('Искусство преображения пространства', home_html)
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

    def test_portal_register_requires_pd_consent(self):
        bad_res = self.client.post('/portal/register/', {
            'full_name': 'Анна Тест',
            'phone': '+7 (916) 555-44-33',
        })
        self.assertEqual(bad_res.status_code, 200)
        self.assertEqual(ClientAccount.objects.count(), 0)

        ok_res = self.client.post('/portal/register/', {
            'full_name': 'Анна Тест',
            'phone': '+7 (916) 555-44-33',
            'pd_consent': '1',
            'marketing_consent': '1',
        })
        self.assertEqual(ok_res.status_code, 302)
        acc = ClientAccount.objects.get()
        self.assertTrue(acc.pd_consent)
        self.assertTrue(acc.marketing_consent)
        self.assertIsNotNone(acc.consent_timestamp)
