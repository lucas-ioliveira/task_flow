from workspace.models import WorkspaceInvite, WorkspaceMember
from workspace.repository import WorkSpaceRepository

VALID_MEMBER_ROLES = {WorkspaceMember.ROLE_EDITOR, WorkspaceMember.ROLE_VIEWER}


class WorkSpaceService:
    @staticmethod
    def create_work_space(data):
        title = (data.get('title') or '').strip()
        user = data.get('user')
        if not title or not user:
            return None
        return WorkSpaceRepository.create_work_space(title, user)

    @staticmethod
    def update_work_space(data):
        work_space_id = data.get('work_space_id')
        title = (data.get('title') or '').strip()
        user = data.get('user')
        if not work_space_id or not title or not user:
            return None
        return WorkSpaceRepository.update_work_space(work_space_id, title, user)

    @staticmethod
    def delete_work_space(work_space_id, user):
        if not work_space_id or not user:
            return None
        return WorkSpaceRepository.delete_work_space_by_id(work_space_id, user)

    @staticmethod
    def send_invite(work_space_id, inviter, identifier, role):
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=inviter, require_owner=True)
        if not work_space:
            return {'error': True, 'message': 'Apenas o dono pode convidar membros.'}

        if role not in VALID_MEMBER_ROLES:
            return {'error': True, 'message': 'Papel inválido selecionado.'}

        target_user = WorkSpaceRepository.find_user_by_identifier(identifier)
        if not target_user:
            return {'error': True, 'message': 'Usuário não encontrado pelo e-mail ou username informado.'}

        if target_user.id == work_space.user_id:
            return {'error': True, 'message': 'Este usuário já é o dono do espaço de trabalho.'}

        if WorkspaceMember.objects.filter(work_space=work_space, user=target_user, active=True).exists():
            return {'error': True, 'message': 'Este usuário já é membro deste espaço de trabalho.'}

        if WorkspaceInvite.objects.filter(
            work_space=work_space,
            invited_user=target_user,
            status=WorkspaceInvite.STATUS_PENDING,
            active=True,
        ).exists():
            return {'error': True, 'message': 'Já existe um convite pendente para este usuário.'}

        WorkspaceInvite.objects.create(
            work_space=work_space,
            invited_user=target_user,
            invited_by=inviter,
            role=role,
            status=WorkspaceInvite.STATUS_PENDING,
        )
        return {'error': False, 'message': f'Convite enviado para {target_user.username}!'}

    @staticmethod
    def respond_invite(invite_id, user, accept=True):
        invite = (
            WorkspaceInvite.objects.select_related('work_space')
            .filter(
                id=invite_id,
                invited_user=user,
                status=WorkspaceInvite.STATUS_PENDING,
                active=True,
                work_space__active=True,
            )
            .first()
        )
        if not invite:
            return {'error': True, 'message': 'Convite não encontrado ou já respondido.'}

        if accept:
            invite.status = WorkspaceInvite.STATUS_ACCEPTED
            invite.save(update_fields=['status', 'updated_at'])
            WorkspaceMember.objects.update_or_create(
                work_space=invite.work_space,
                user=user,
                defaults={
                    'role': invite.role,
                    'invited_by': invite.invited_by,
                    'active': True,
                },
            )
            return {'error': False, 'message': f'Você entrou no espaço "{invite.work_space.title}"!'}

        invite.status = WorkspaceInvite.STATUS_DECLINED
        invite.save(update_fields=['status', 'updated_at'])
        return {'error': False, 'message': 'Convite recusado.'}

    @staticmethod
    def cancel_invite(invite_id, owner):
        invite = (
            WorkspaceInvite.objects.select_related('work_space')
            .filter(
                id=invite_id,
                work_space__user=owner,
                status=WorkspaceInvite.STATUS_PENDING,
                active=True,
            )
            .first()
        )
        if not invite:
            return False
        invite.active = False
        invite.save(update_fields=['active', 'updated_at'])
        return True

    @staticmethod
    def update_member_role(work_space_id, member_id, owner, new_role):
        if new_role not in VALID_MEMBER_ROLES:
            return False
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=owner, require_owner=True)
        if not work_space:
            return False
        membership = WorkspaceMember.objects.filter(
            id=member_id,
            work_space=work_space,
            active=True,
        ).first()
        if not membership:
            return False
        membership.role = new_role
        membership.save(update_fields=['role', 'updated_at'])
        return True

    @staticmethod
    def remove_member(work_space_id, member_id, actor):
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=actor)
        if not work_space:
            return False
        membership = WorkspaceMember.objects.filter(
            id=member_id,
            work_space=work_space,
            active=True,
        ).first()
        if not membership:
            return False
        # Dono pode remover qualquer membro; membro pode sair por conta própria
        if work_space.user_id != actor.id and membership.user_id != actor.id:
            return False
        membership.active = False
        membership.save(update_fields=['active', 'updated_at'])
        return True
