from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View

from shared.utils import safe_redirect_back
from workspace.models import WorkspaceMember
from workspace.repository import WorkSpaceRepository
from workspace.service import WorkSpaceService


@method_decorator(login_required, name='dispatch')
class WorkSpaceView(View):
    template_name = 'workspace/workspace.html'

    def get(self, request):
        workspaces = list(WorkSpaceRepository.get_all_work_space(request.user))
        for ws in workspaces:
            role = WorkSpaceRepository.get_user_role(ws, request.user)
            ws.user_role = role
            ws.is_owner = role == WorkspaceMember.ROLE_OWNER
            active_members = [m for m in ws.memberships.all() if m.active]
            ws.member_count = 1 + len(active_members)
            ws.my_membership_id = next((m.id for m in active_members if m.user_id == request.user.id), None)

        pending_invites = WorkSpaceRepository.get_pending_invites_for_user(request.user)

        context = {
            'work_space': workspaces,
            'pending_invites': pending_invites,
        }
        return render(request, self.template_name, context)

    def post(self, request):
        data = {
            'title': request.POST.get('title'),
            'user': request.user,
        }
        work_space = WorkSpaceService.create_work_space(data)
        if not work_space:
            messages.error(request, 'Ocorreu um erro ao criar o espaço de trabalho!')
            return redirect('work-space')
        messages.success(request, 'Espaço de trabalho criado com sucesso!')
        return redirect('work-space')


@method_decorator(login_required, name='dispatch')
class WorkSpaceEditarView(View):

    def post(self, request, work_space_id):
        data = {
            'work_space_id': work_space_id,
            'title': request.POST.get('titulo_update'),
            'user': request.user,
        }
        work_space = WorkSpaceService.update_work_space(data)
        if not work_space:
            messages.error(request, 'Apenas o dono pode editar este espaço de trabalho!')
            return redirect('work-space')
        messages.success(request, 'Espaço de trabalho editado com sucesso!')
        return redirect('work-space')


@method_decorator(login_required, name='dispatch')
class WorkSpaceDeletarView(View):

    def post(self, request, work_space_id):
        work_space = WorkSpaceService.delete_work_space(work_space_id, request.user)
        if not work_space:
            messages.error(request, 'Apenas o dono pode excluir este espaço de trabalho!')
            return redirect('work-space')
        messages.success(request, 'Espaço de trabalho deletado com sucesso!')
        return redirect('work-space')


@method_decorator(login_required, name='dispatch')
class WorkspaceInviteCreateView(View):
    def post(self, request, work_space_id):
        result = WorkSpaceService.send_invite(
            work_space_id=work_space_id,
            inviter=request.user,
            identifier=request.POST.get('identifier'),
            role=request.POST.get('role'),
        )
        if result['error']:
            messages.error(request, result['message'])
        else:
            messages.success(request, result['message'])
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class WorkspaceInviteAcceptView(View):
    def post(self, request, invite_id):
        result = WorkSpaceService.respond_invite(invite_id, request.user, accept=True)
        if result['error']:
            messages.error(request, result['message'])
        else:
            messages.success(request, result['message'])
        return redirect('work-space')


@method_decorator(login_required, name='dispatch')
class WorkspaceInviteDeclineView(View):
    def post(self, request, invite_id):
        result = WorkSpaceService.respond_invite(invite_id, request.user, accept=False)
        if result['error']:
            messages.error(request, result['message'])
        else:
            messages.info(request, result['message'])
        return redirect('work-space')


@method_decorator(login_required, name='dispatch')
class WorkspaceInviteCancelView(View):
    def post(self, request, invite_id):
        ok = WorkSpaceService.cancel_invite(invite_id, request.user)
        if ok:
            messages.success(request, 'Convite cancelado.')
        else:
            messages.error(request, 'Não foi possível cancelar o convite.')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class WorkspaceMemberRoleUpdateView(View):
    def post(self, request, work_space_id, member_id):
        ok = WorkSpaceService.update_member_role(
            work_space_id, member_id, request.user, request.POST.get('role')
        )
        if ok:
            messages.success(request, 'Papel do membro atualizado!')
        else:
            messages.error(request, 'Não foi possível atualizar o papel do membro.')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class WorkspaceMemberRemoveView(View):
    def post(self, request, work_space_id, member_id):
        ok = WorkSpaceService.remove_member(work_space_id, member_id, request.user)
        if ok:
            messages.success(request, 'Participação removida com sucesso.')
        else:
            messages.error(request, 'Não foi possível remover o membro.')
        return redirect('work-space')
