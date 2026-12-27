from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from profiles.models import ContactDetails


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost'])
class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='joao',
            email='joao@example.com',
            password='Password123!',
            first_name='João',
            last_name='Pedro',
        )
        self.other = User.objects.create_user(
            username='maria',
            email='maria@example.com',
            password='Password123!',
            first_name='Maria',
            last_name='Clara',
        )

    def test_user_update_requires_login(self):
        response = self.client.post(
            reverse('user-update', args=[self.user.id]),
            {'first_name': 'Hacker', 'last_name': 'X', 'email': 'h@example.com'},
        )
        self.assertEqual(response.status_code, 302)

    def test_user_cannot_update_another_users_profile(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse('user-update', args=[self.user.id]),
            {'first_name': 'Alterado', 'last_name': 'Malicioso', 'email': 'evil@example.com'},
        )
        self.assertEqual(response.status_code, 403)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'João')

    def test_user_can_update_own_profile_and_address(self):
        self.client.force_login(self.user)

        resp_user = self.client.post(
            reverse('user-update', args=[self.user.id]),
            {'first_name': 'João Lucas', 'last_name': 'Oliveira', 'email': 'joao.lucas@example.com'},
        )
        self.assertRedirects(resp_user, reverse('profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'João Lucas')
        self.assertEqual(self.user.email, 'joao.lucas@example.com')

        resp_addr = self.client.post(
            reverse('address-update'),
            {
                'cep': '01001-000',
                'logradouro': 'Praça da Sé',
                'numero': '100',
                'bairro': 'Sé',
                'cidade': 'São Paulo',
                'uf': 'sp',
                'complemento': 'Apto 10',
                'telefone': '(11) 99999-8888',
            },
        )
        self.assertRedirects(resp_addr, reverse('profile'))
        contact = ContactDetails.objects.get(user=self.user)
        self.assertEqual(contact.cep, '01001000')
        self.assertEqual(contact.state, 'SP')
        self.assertEqual(contact.phone, '11999998888')
