from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from tasks.models import SubTask, Tag, Task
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
            due_date=timezone.localdate() - timedelta(days=1),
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
        self.assertFalse(self.task.is_overdue)

        self.client.post(
            reverse('task-update-status', args=[self.task.id]),
            {'task_status_update': 'In progress'},
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'In progress')
        self.assertIsNone(self.task.completed_at)
        self.assertTrue(self.task.is_overdue)

    def test_other_user_cannot_view_workspace_tasks_or_modify_tasks(self):
        self.client.force_login(self.attacker)

        resp_list = self.client.get(reverse('tasks', args=[self.ws.id]))
        self.assertEqual(resp_list.status_code, 404)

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

    def test_tags_lifecycle_and_task_assignment(self):
        self.client.force_login(self.owner)

        self.client.post(
            reverse('tag-create', args=[self.ws.id]),
            {'name': 'Backend', 'color': '#ef4444'},
        )
        tag = Tag.objects.get(work_space=self.ws, name='Backend')
        self.assertEqual(tag.color, '#ef4444')

        today_str = timezone.localdate().isoformat()
        self.client.post(
            reverse('task-create'),
            {
                'work_space_id': self.ws.id,
                'title': 'Com Tag e Prazo',
                'description': 'Detalhes',
                'status': 'To do',
                'priority': 'Urgent',
                'due_date': today_str,
                'tags': [str(tag.id)],
            },
        )
        created = Task.objects.get(title='Com Tag e Prazo')
        self.assertTrue(created.is_due_today)
        self.assertIn(tag, created.tags.all())

        # Attacker cannot delete owner's tag
        self.client.force_login(self.attacker)
        self.client.post(reverse('tag-delete', args=[tag.id]))
        tag.refresh_from_db()
        self.assertTrue(tag.active)

    def test_subtasks_crud_and_isolation(self):
        self.client.force_login(self.owner)

        resp_create = self.client.post(
            reverse('subtask-list-create', args=[self.task.id]),
            {'title': 'Escrever testes de unidade'},
        )
        self.assertEqual(resp_create.status_code, 201)
        data = resp_create.json()
        self.assertEqual(data['total_count'], 1)
        self.assertEqual(data['completed_count'], 0)
        st_id = data['subtasks'][0]['id']

        resp_toggle = self.client.post(reverse('subtask-toggle', args=[st_id]))
        self.assertEqual(resp_toggle.status_code, 200)
        self.assertEqual(resp_toggle.json()['completed_count'], 1)

        # Attacker cannot toggle or delete owner's subtask
        self.client.force_login(self.attacker)
        self.assertEqual(self.client.post(reverse('subtask-toggle', args=[st_id])).status_code, 404)
        self.assertEqual(self.client.post(reverse('subtask-delete', args=[st_id])).status_code, 404)

        # Owner deletes subtask
        self.client.force_login(self.owner)
        resp_del = self.client.post(reverse('subtask-delete', args=[st_id]))
        self.assertEqual(resp_del.status_code, 200)
        self.assertEqual(resp_del.json()['total_count'], 0)
        self.assertFalse(SubTask.objects.get(id=st_id).active)

    def test_export_csv_and_pdf_report_and_isolation(self):
        self.client.force_login(self.owner)

        csv_resp = self.client.get(reverse('tasks-export-csv', args=[self.ws.id]))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn('text/csv', csv_resp['Content-Type'])
        self.assertIn('Implementar testes', csv_resp.content.decode('utf-8-sig'))

        pdf_resp = self.client.get(reverse('tasks-export-pdf', args=[self.ws.id]))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertIn('Implementar testes', pdf_resp.content.decode('utf-8'))

        # Attacker gets 404
        self.client.force_login(self.attacker)
        self.assertEqual(self.client.get(reverse('tasks-export-csv', args=[self.ws.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse('tasks-export-pdf', args=[self.ws.id])).status_code, 404)

    def test_shared_workspace_editor_and_viewer_permissions_and_comments(self):
        from workspace.models import WorkspaceMember

        editor = User.objects.create_user(username='ws_editor', password='Password123!')
        viewer = User.objects.create_user(username='ws_viewer', password='Password123!')
        WorkspaceMember.objects.create(work_space=self.ws, user=editor, role=WorkspaceMember.ROLE_EDITOR)
        WorkspaceMember.objects.create(work_space=self.ws, user=viewer, role=WorkspaceMember.ROLE_VIEWER)

        # Editor can view Kanban, create task assigned to viewer, and comment
        self.client.force_login(editor)
        self.assertEqual(self.client.get(reverse('tasks', args=[self.ws.id])).status_code, 200)
        self.client.post(
            reverse('task-create'),
            {
                'work_space_id': self.ws.id,
                'title': 'Tarefa Colaborativa',
                'description': 'Criada pelo editor',
                'status': 'To do',
                'priority': 'Medium',
                'assignee': str(viewer.id),
            },
        )
        collab_task = Task.objects.get(title='Tarefa Colaborativa')
        self.assertEqual(collab_task.assignee_id, viewer.id)

        # Viewer can view Kanban, export CSV, and post a comment
        self.client.force_login(viewer)
        self.assertEqual(self.client.get(reverse('tasks', args=[self.ws.id])).status_code, 200)
        self.assertEqual(self.client.get(reverse('tasks-export-csv', args=[self.ws.id])).status_code, 200)

        comment_resp = self.client.post(
            reverse('comment-list-create', args=[collab_task.id]),
            {'content': 'Revisado pelo visualizador!'},
        )
        self.assertEqual(comment_resp.status_code, 201)
        comment_id = comment_resp.json()['comments'][0]['id']

        # Viewer gets 403 when trying to create, edit, move, or delete tasks/subtasks
        create_resp = self.client.post(
            reverse('task-create'),
            {
                'work_space_id': self.ws.id,
                'title': 'Proibida',
                'status': 'To do',
                'priority': 'Low',
            },
        )
        self.assertEqual(create_resp.status_code, 403)
        self.assertEqual(
            self.client.post(
                reverse('task-update-status', args=[collab_task.id]),
                {'task_status_update': 'Done'},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse('subtask-list-create', args=[collab_task.id]),
                {'title': 'Sub proibida'},
            ).status_code,
            403,
        )

        # Editor cannot delete viewer's comment (403), but owner can (200)
        self.client.force_login(editor)
        self.assertEqual(self.client.post(reverse('comment-delete', args=[comment_id])).status_code, 403)

        self.client.force_login(self.owner)
        del_resp = self.client.post(reverse('comment-delete', args=[comment_id]))
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(len(del_resp.json()['comments']), 0)
