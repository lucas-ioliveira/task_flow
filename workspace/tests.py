from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from workspace.models import WorkSpace, WorkspaceInvite, WorkspaceMember


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost'])
class WorkSpaceTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', email='owner@example.com', password='Password123!')
        self.editor = User.objects.create_user(username='editor', email='editor@example.com', password='Password123!')
        self.attacker = User.objects.create_user(username='attacker', email='attacker@example.com', password='Password123!')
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

    def test_invite_accept_role_change_and_leave_flow(self):
        # Owner sends invite by email
        self.client.force_login(self.owner)
        self.client.post(
            reverse('workspace-invite-create', args=[self.ws.id]),
            {'identifier': 'editor@example.com', 'role': 'editor'},
        )
        invite = WorkspaceInvite.objects.get(work_space=self.ws, invited_user=self.editor)
        self.assertEqual(invite.status, WorkspaceInvite.STATUS_PENDING)

        # Invited user sees pending invite and accepts
        self.client.force_login(self.editor)
        ws_page = self.client.get(reverse('work-space'))
        self.assertEqual(ws_page.status_code, 200)
        self.assertEqual(ws_page.context['pending_invites'].count(), 1)

        self.client.post(reverse('workspace-invite-accept', args=[invite.id]))
        invite.refresh_from_db()
        self.assertEqual(invite.status, WorkspaceInvite.STATUS_ACCEPTED)

        membership = WorkspaceMember.objects.get(work_space=self.ws, user=self.editor, active=True)
        self.assertEqual(membership.role, WorkspaceMember.ROLE_EDITOR)

        # Owner changes role to viewer
        self.client.force_login(self.owner)
        self.client.post(
            reverse('workspace-member-role', args=[self.ws.id, membership.id]),
            {'role': 'viewer'},
        )
        membership.refresh_from_db()
        self.assertEqual(membership.role, WorkspaceMember.ROLE_VIEWER)

        # Member leaves workspace
        self.client.force_login(self.editor)
        self.client.post(reverse('workspace-member-remove', args=[self.ws.id, membership.id]))
        membership.refresh_from_db()
        self.assertFalse(membership.active)

    def test_invite_decline_does_not_add_member(self):
        self.client.force_login(self.owner)
        self.client.post(
            reverse('workspace-invite-create', args=[self.ws.id]),
            {'identifier': 'editor', 'role': 'viewer'},
        )
        invite = WorkspaceInvite.objects.get(work_space=self.ws, invited_user=self.editor)

        self.client.force_login(self.editor)
        self.client.post(reverse('workspace-invite-decline', args=[invite.id]))
        invite.refresh_from_db()
        self.assertEqual(invite.status, WorkspaceInvite.STATUS_DECLINED)
        self.assertFalse(WorkspaceMember.objects.filter(work_space=self.ws, user=self.editor, active=True).exists())
