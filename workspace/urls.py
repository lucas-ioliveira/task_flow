from django.urls import path

from workspace.views import (
    WorkSpaceDeletarView,
    WorkSpaceEditarView,
    WorkspaceInviteAcceptView,
    WorkspaceInviteCancelView,
    WorkspaceInviteCreateView,
    WorkspaceInviteDeclineView,
    WorkspaceMemberRemoveView,
    WorkspaceMemberRoleUpdateView,
    WorkSpaceView,
)

urlpatterns = [
    path('', WorkSpaceView.as_view(), name='work-space'),
    path('<int:work_space_id>/update/', WorkSpaceEditarView.as_view(), name='work-space-update'),
    path('<int:work_space_id>/delete/', WorkSpaceDeletarView.as_view(), name='work-space-delete'),
    # Collaboration: Invites & Members
    path('<int:work_space_id>/invites/', WorkspaceInviteCreateView.as_view(), name='workspace-invite-create'),
    path('invites/<int:invite_id>/accept/', WorkspaceInviteAcceptView.as_view(), name='workspace-invite-accept'),
    path('invites/<int:invite_id>/decline/', WorkspaceInviteDeclineView.as_view(), name='workspace-invite-decline'),
    path('invites/<int:invite_id>/cancel/', WorkspaceInviteCancelView.as_view(), name='workspace-invite-cancel'),
    path('<int:work_space_id>/members/<int:member_id>/role/', WorkspaceMemberRoleUpdateView.as_view(), name='workspace-member-role'),
    path('<int:work_space_id>/members/<int:member_id>/remove/', WorkspaceMemberRemoveView.as_view(), name='workspace-member-remove'),
]
