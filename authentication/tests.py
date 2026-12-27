from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost'])
class AuthenticationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
            first_name='Alice',
            last_name='Silva',
        )

    def test_register_creates_user_and_redirects_to_login(self):
        response = self.client.post(
            reverse('register'),
            {
                'first_name': 'Bob',
                'last_name': 'Souza',
                'username': 'bob',
                'email': 'bob@example.com',
                'password': 'Password123!',
                'password2': 'Password123!',
            },
        )
        self.assertRedirects(response, reverse('login'))
        self.assertTrue(User.objects.filter(username='bob').exists())

    def test_login_success_redirects_to_dashboard(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'alice', 'password': 'StrongPassword123!'},
        )
        self.assertRedirects(response, reverse('dashboard'))

    def test_login_invalid_credentials_redirects_to_login_without_referer(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'alice', 'password': 'wrong'},
        )
        self.assertRedirects(response, reverse('login'))

    def test_logout_rejects_get_and_accepts_post(self):
        self.client.force_login(self.user)
        get_response = self.client.get(reverse('logout'))
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(reverse('logout'))
        self.assertRedirects(post_response, '/')

    def test_change_password_requires_authentication(self):
        response = self.client.get(reverse('change_password'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/', response.url)

    def test_password_reset_flow_pages_work(self):
        get_resp = self.client.get(reverse('password_reset'))
        self.assertEqual(get_resp.status_code, 200)

        post_resp = self.client.post(reverse('password_reset'), {'email': 'alice@example.com'})
        self.assertRedirects(post_resp, reverse('password_reset_done'))
