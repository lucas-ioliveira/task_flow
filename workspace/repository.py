import logging

from django.contrib.auth.models import User
from django.db import DatabaseError
from django.db.models import Q

from workspace.models import WorkSpace, WorkspaceInvite, WorkspaceMember

logger = logging.getLogger(__name__)


class WorkSpaceRepository:
    @staticmethod
    def get_all_work_space(user):
        """Retorna todos os workspaces ativos que o usuário possui ou dos quais é membro."""
        return (
            WorkSpace.objects.filter(active=True)
            .filter(Q(user=user) | Q(memberships__user=user, memberships__active=True))
            .distinct()
            .select_related('user')
            .prefetch_related('memberships__user')
            .order_by('created_at')
        )

    @staticmethod
    def get_work_space_by_id(work_space_id, user=None, require_owner=False):
        qs = WorkSpace.objects.filter(id=work_space_id, active=True).select_related('user')
        if user is not None:
            if require_owner:
                qs = qs.filter(user=user)
            else:
                qs = qs.filter(Q(user=user) | Q(memberships__user=user, memberships__active=True)).distinct()
        return qs.first()

    @staticmethod
    def get_user_role(work_space, user):
        if not work_space or not user or not user.is_authenticated:
            return None
        if work_space.user_id == user.id:
            return WorkspaceMember.ROLE_OWNER
        membership = WorkspaceMember.objects.filter(
            work_space=work_space,
            user=user,
            active=True,
        ).first()
        return membership.role if membership else None

    @staticmethod
    def can_view(work_space, user):
        return WorkSpaceRepository.get_user_role(work_space, user) in (
            WorkspaceMember.ROLE_OWNER,
            WorkspaceMember.ROLE_EDITOR,
            WorkspaceMember.ROLE_VIEWER,
        )

    @staticmethod
    def can_edit(work_space, user):
        return WorkSpaceRepository.get_user_role(work_space, user) in (
            WorkspaceMember.ROLE_OWNER,
            WorkspaceMember.ROLE_EDITOR,
        )

    @staticmethod
    def is_owner(work_space, user):
        return WorkSpaceRepository.get_user_role(work_space, user) == WorkspaceMember.ROLE_OWNER

    @staticmethod
    def get_workspace_participants(work_space):
        """Retorna lista de usuários (dono + membros ativos) para atribuição de tarefas."""
        members = (
            WorkspaceMember.objects.filter(work_space=work_space, active=True)
            .select_related('user')
            .order_by('user__first_name', 'user__username')
        )
        seen = {work_space.user_id}
        participants = [work_space.user]
        for m in members:
            if m.user_id not in seen:
                seen.add(m.user_id)
                participants.append(m.user)
        return participants

    @staticmethod
    def get_active_memberships(work_space):
        return (
            WorkspaceMember.objects.filter(work_space=work_space, active=True)
            .select_related('user')
            .order_by('created_at')
        )

    @staticmethod
    def get_pending_invites_for_workspace(work_space):
        return (
            WorkspaceInvite.objects.filter(
                work_space=work_space,
                status=WorkspaceInvite.STATUS_PENDING,
                active=True,
            )
            .select_related('invited_user', 'invited_by')
            .order_by('-created_at')
        )

    @staticmethod
    def get_pending_invites_for_user(user):
        return (
            WorkspaceInvite.objects.filter(
                invited_user=user,
                status=WorkspaceInvite.STATUS_PENDING,
                active=True,
                work_space__active=True,
            )
            .select_related('work_space', 'invited_by')
            .order_by('-created_at')
        )

    @staticmethod
    def find_user_by_identifier(identifier):
        identifier = (identifier or '').strip()
        if not identifier:
            return None
        return User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier)).first()

    @staticmethod
    def create_work_space(title, user):
        try:
            return WorkSpace.objects.create(title=title, user=user)
        except DatabaseError:
            logger.exception("Erro ao criar workspace para o usuário %s", user)
            return None

    @staticmethod
    def update_work_space(work_space_id, title, user):
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user, require_owner=True)
        if not work_space:
            return None
        try:
            work_space.title = title
            work_space.save(update_fields=['title', 'updated_at'])
            return work_space
        except DatabaseError:
            logger.exception("Erro ao atualizar workspace %s", work_space_id)
            return None

    @staticmethod
    def delete_work_space_by_id(work_space_id, user):
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user, require_owner=True)
        if not work_space:
            return None
        try:
            work_space.active = False
            work_space.save(update_fields=['active', 'updated_at'])
            return work_space
        except DatabaseError:
            logger.exception("Erro ao deletar workspace %s", work_space_id)
            return None
