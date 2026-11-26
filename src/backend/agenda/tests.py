from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from .models import Activity


class ActivityTests(TestCase):
    def setUp(self):
        self.activity = Activity.objects.create(
            title='Caminhada no parque', city='Brasília', place='Parque da Cidade',
            starts_at=timezone.now(), capacity=20, published=True,
        )
        Activity.objects.create(
            title='Rascunho privado', city='Brasília', place='Parque',
            starts_at=timezone.now(), capacity=5,
        )

    def test_interface_reads_database_and_hides_drafts(self):
        response = self.client.get('/')
        self.assertContains(response, self.activity.title)
        self.assertNotContains(response, 'Rascunho privado')

    def test_api_reads_only_published_activities(self):
        data = self.client.get('/api/v1/atividades/').json()['results']
        self.assertEqual([record['id'] for record in data], [self.activity.id])

    def test_capacity_is_validated_in_form_and_database(self):
        self.activity.capacity = 0
        with self.assertRaises(ValidationError):
            self.activity.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.activity.save()

    def test_anonymous_user_cannot_create_activities(self):
        response = self.client.post('/admin/agenda/activity/add/', {'title': 'Tentativa'})
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)
        self.assertEqual(Activity.objects.count(), 2)

    def test_html_is_escaped(self):
        self.activity.title = '<script>alert(1)</script>'
        self.activity.save()
        self.assertContains(self.client.get('/'), '&lt;script&gt;alert(1)&lt;/script&gt;')

    @override_settings(APP_VERSION='1.0.0')
    def test_health_reports_running_version(self):
        self.assertEqual(self.client.get('/health/').json(), {'status': 'ok', 'version': '1.0.0'})

    def test_health_fails_when_database_is_unavailable(self):
        with patch('agenda.views.connection.cursor', side_effect=DatabaseError('offline')):
            response = self.client.get('/health/')
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('offline', response.content.decode())

    def test_signup_register_and_cancel(self):
        from datetime import timedelta
        self.activity.starts_at += timedelta(days=1)
        self.activity.save()
        response = self.client.post('/cadastro/', {'username': 'participante', 'password1': 'examplePass_017a',
                                                   'password2': 'examplePass_017a'})
        self.assertRedirects(response, '/')
        url = f'/atividades/{self.activity.pk}/inscricao/'
        self.client.post(url, {'acao': 'inscrever'})
        self.client.post(url, {'acao': 'inscrever'})
        self.assertEqual(self.activity.registrations.filter(confirmed=True).count(), 1)
        self.assertContains(self.client.get('/inscricoes/'), 'Confirmada')
        self.client.post(url, {'acao': 'cancelar'})
        self.assertContains(self.client.get('/inscricoes/'), 'Cancelada')

    def test_filter_pagination_and_private_detail(self):
        url = '/api/v1/atividades/'
        self.assertEqual(self.client.get(url, {'cidade': 'Salvador'}).json()['count'], 0)
        self.assertEqual(self.client.get(url, {'page_size': 0}).status_code, 400)
        self.assertEqual(self.client.get(url, {'page': 2}).status_code, 404)
        draft = Activity.objects.get(published=False)
        self.assertEqual(self.client.get(f'{url}{draft.pk}/').status_code, 404)

    def test_weather_outage_preserves_detail(self):
        self.activity.latitude, self.activity.longitude = -23, -46
        self.activity.save()
        with patch('agenda.weather.requests.get', side_effect=TimeoutError):
            self.assertContains(self.client.get(f'/atividades/{self.activity.id}/'), 'Previsão indisponível')
