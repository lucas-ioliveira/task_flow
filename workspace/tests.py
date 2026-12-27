from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from workspace.models import WorkSpace


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost'])
class WorkSpaceTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='Password123!')
        self.attacker = User.objects.create_user(username='attacker', password='Password123!')
        self.ws = WorkSpace.objects.create(user=self.owner, title='Workspace Original')

    def test_owner_can_create_update_and_delete_workspace(self):
        self.client.force_login(self.owner)

        resp_create = self.client.post(reverse('work-space'), {'title': 'Novo Espaço'})
        self.assertRedirects(resp_create, reverse('work-space'))
        self.assertTrue(WorkSpace.objects.filter(user=self.owner, title='Novo Espaço').exists())

        resp_update = self.client.post(
            reverse('work-space-update', args=[self.ws.id]),
            {'titulo_update': 'Workspace Renomeado'},
        )
        self.assertRedirects(resp_update, reverse('work-space'))
        self.ws.refresh_from_db()
        self.assertEqual(self.ws.title, 'Workspace Renomeado')

        resp_delete = self.client.post(reverse('work-space-delete', args=[self.ws.id]))
        self.assertRedirects(resp_delete, reverse('work-space'))
        self.ws.refresh_from_db()
        self.assertFalse(self.ws.active)

    def test_other_user_cannot_update_or_delete_owners_workspace(self):
        self.client.force_login(self.attacker)

        self.client.post(
            reverse('work-space-update', args=[self.ws.id]),
            {'titulo_update': 'Hackeado'},
        )
        self.ws.refresh_from_db()
        self.assertEqual(self.ws.title, 'Workspace Original')

        self.client.post(reverse('work-space-delete', args=[self.ws.id]))
        self.ws.refresh_from_db()
        self.assertTrue(self.ws.active)
