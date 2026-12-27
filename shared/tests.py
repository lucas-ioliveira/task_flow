from django.test import TestCase, override_settings


@override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver', 'localhost'])
class CustomErrorPagesTests(TestCase):
    def test_custom_404_page_renders_for_unknown_route(self):
        response = self.client.get('/rota-que-nao-existe-404/')
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'Página não encontrada', status_code=404)
        self.assertContains(response, 'Erro 404', status_code=404)
