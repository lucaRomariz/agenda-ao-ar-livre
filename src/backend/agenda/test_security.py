from http.client import HTTPConnection

from django.test import LiveServerTestCase


class PassiveHTTPTests(LiveServerTestCase):
    """Inspeção passiva de respostas normais do servidor Django de teste."""

    def test_public_response_headers_and_private_redirect(self):
        from urllib.parse import urlsplit
        url = urlsplit(self.live_server_url)
        connection = HTTPConnection(url.hostname, url.port, timeout=5)
        try:
            for path, expected in [('/', 200), ('/api/v1/atividades/', 200), ('/relatorio/', 302)]:
                connection.request('GET', path)
                response = connection.getresponse()
                self.assertEqual(response.status, expected)
                self.assertEqual(response.getheader('X-Content-Type-Options'), 'nosniff')
                self.assertEqual(response.getheader('X-Frame-Options'), 'DENY')
                response.read()
        finally:
            connection.close()
