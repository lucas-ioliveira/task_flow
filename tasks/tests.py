from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from tasks.models import Task
from workspace.models import WorkSpace


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost'])
class TaskTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='taskowner', password='Password123!')
        self.attacker = User.objects.create_user(username='taskattacker', password='Password123!')
        self.ws = WorkSpace.objects.create(user=self.owner, title='Sprint 1')
        self.task = Task.objects.create(
            user=self.owner,
            work_space=self.ws,
            title='Implementar testes',
            description='Cobertura básica',
            status='To do',
            priority='High',
        )

    def test_status_update_sets_and_clears_completed_at(self):
        self.client.force_login(self.owner)

        self.client.post(
            reverse('task-update-status', args=[self.task.id]),
            {'task_status_update': 'Done'},
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'Done')
        self.assertIsNotNone(self.task.completed_at)

        self.client.post(
            reverse('task-update-status', args=[self.task.id]),
            {'task_status_update': 'In progress'},
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'In progress')
        self.assertIsNone(self.task.completed_at)

    def test_other_user_cannot_view_workspace_tasks_or_modify_tasks(self):
        self.client.force_login(self.attacker)

        # Cannot access owner's Kanban
        resp_list = self.client.get(reverse('tasks', args=[self.ws.id]))
        self.assertEqual(resp_list.status_code, 404)

        # Cannot create task in owner's workspace
        self.client.post(
            reverse('task-create'),
            {
                'work_space_id': self.ws.id,
                'title': 'Intrusa',
                'description': '',
                'status': 'To do',
                'priority': 'Low',
            },
        )
        self.assertFalse(Task.objects.filter(title='Intrusa').exists())

        # Cannot update status, edit, or delete owner's task
        self.client.post(
            reverse('task-update-status', args=[self.task.id]),
            {'task_status_update': 'Done'},
        )
        self.client.post(
            reverse('task-update', args=[self.task.id]),
            {
                'title_update': 'Alterada',
                'description_update': '',
                'priority_update': 'Low',
                'status_update': 'Done',
            },
        )
        self.client.post(reverse('task-delete', args=[self.task.id]))

        self.task.refresh_from_db()
        self.assertEqual(self.task.title, 'Implementar testes')
        self.assertEqual(self.task.status, 'To do')
        self.assertTrue(self.task.active)
