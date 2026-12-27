from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from tasks.models import Task
from workspace.models import WorkSpace


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost'])
class DashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='dashuser', password='Password123!')
        self.other = User.objects.create_user(username='otheruser', password='Password123!')

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_aggregates_counts_only_for_logged_in_user(self):
        ws = WorkSpace.objects.create(user=self.user, title='Meu Projeto')
        other_ws = WorkSpace.objects.create(user=self.other, title='Outro Projeto')

        Task.objects.create(user=self.user, work_space=ws, title='T1', status='To do', priority='High')
        Task.objects.create(user=self.user, work_space=ws, title='T2', status='To do', priority='Low')
        Task.objects.create(user=self.user, work_space=ws, title='T3', status='In progress', priority='Medium')
        Task.objects.create(user=self.user, work_space=ws, title='T4', status='Done', priority='Urgent')
        Task.objects.create(user=self.other, work_space=other_ws, title='Alheia', status='To do', priority='High')

        self.client.force_login(self.user)
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['todo_count'], 2)
        self.assertEqual(response.context['in_progress_count'], 1)
        self.assertEqual(response.context['paused_count'], 0)
        self.assertEqual(response.context['done_count'], 1)
