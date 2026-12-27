import csv
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.utils.text import slugify
from django.views import View

from shared.utils import safe_redirect_back
from tasks.repository import TaskRepository
from tasks.service import TasksServices
from workspace.models import WorkspaceMember
from workspace.repository import WorkSpaceRepository


def _serialize_subtasks_summary(task_id):
    subtasks = list(TaskRepository.get_subtasks(task_id))
    return {
        'subtasks': [
            {
                'id': st.id,
                'title': st.title,
                'is_completed': st.is_completed,
            }
            for st in subtasks
        ],
        'completed_count': sum(1 for st in subtasks if st.is_completed),
        'total_count': len(subtasks),
    }


def _serialize_comments(task, current_user):
    comments = list(TaskRepository.get_comments(task.id))
    is_owner = WorkSpaceRepository.is_owner(task.work_space, current_user)
    return {
        'comments': [
            {
                'id': c.id,
                'author_name': c.author.get_full_name() or c.author.username,
                'author_initial': (c.author.first_name or c.author.username)[:1].upper(),
                'content': c.content,
                'created_at': c.created_at.strftime('%d/%m/%Y %H:%M'),
                'can_delete': c.author_id == current_user.id or is_owner,
            }
            for c in comments
        ]
    }


@method_decorator(login_required, name='dispatch')
class TasksListView(View):
    template_name = 'tasks/tasks.html'

    def get(self, request, work_space_id):
        current_workspace = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=request.user)
        if not current_workspace:
            raise Http404("Espaço de trabalho não encontrado.")

        user_role = WorkSpaceRepository.get_user_role(current_workspace, request.user)
        can_edit = user_role in (WorkspaceMember.ROLE_OWNER, WorkspaceMember.ROLE_EDITOR)
        is_owner = user_role == WorkspaceMember.ROLE_OWNER

        work_space = WorkSpaceRepository.get_all_work_space(request.user)
        status = TaskRepository.get_status_choices()
        priority = TaskRepository.get_priority_choices()
        tags = TaskRepository.get_workspace_tags(work_space_id)
        participants = WorkSpaceRepository.get_workspace_participants(current_workspace)
        memberships = list(WorkSpaceRepository.get_active_memberships(current_workspace))
        pending_invites = (
            list(WorkSpaceRepository.get_pending_invites_for_workspace(current_workspace))
            if is_owner
            else []
        )
        my_membership = next((m for m in memberships if m.user_id == request.user.id), None)

        done = list(TaskRepository.get_tasks_by_status(work_space_id, request.user, 'Done'))
        todo = list(TaskRepository.get_tasks_by_status(work_space_id, request.user, 'To do'))
        in_progress = list(TaskRepository.get_tasks_by_status(work_space_id, request.user, 'In progress'))
        paused = list(TaskRepository.get_tasks_by_status(work_space_id, request.user, 'Paused'))

        all_tasks = todo + in_progress + paused + done

        calendar_tasks = [
            {
                'id': t.id,
                'title': t.title,
                'status': t.status,
                'priority': t.priority,
                'due_date': t.due_date.isoformat() if t.due_date else None,
                'is_overdue': t.is_overdue,
                'is_due_today': t.is_due_today,
            }
            for t in all_tasks
        ]

        context = {
            'work_space': work_space,
            'current_workspace': current_workspace,
            'work_space_name': current_workspace.title,
            'work_space_id': current_workspace.id,
            'user_role': user_role,
            'can_edit': can_edit,
            'is_owner': is_owner,
            'participants': participants,
            'memberships': memberships,
            'pending_invites': pending_invites,
            'my_membership': my_membership,
            'status': status,
            'priority': priority,
            'tags': tags,
            'done': done,
            'todo': todo,
            'in_progress': in_progress,
            'paused': paused,
            'all_tasks': all_tasks,
            'calendar_tasks_json': json.dumps(calendar_tasks),
        }
        return render(request, self.template_name, context)


@method_decorator(login_required, name='dispatch')
class TaskCreateView(View):

    def post(self, request):
        data = {
            'work_space_id': request.POST.get('work_space_id'),
            'title': request.POST.get('title'),
            'description': request.POST.get('description'),
            'status': request.POST.get('status'),
            'priority': request.POST.get('priority'),
            'due_date': request.POST.get('due_date'),
            'tag_ids': request.POST.getlist('tags'),
            'assignee_id': request.POST.get('assignee'),
            'user': request.user,
        }
        task, code = TasksServices.create_task(data)
        if code == 403:
            return HttpResponseForbidden('Você tem apenas permissão de visualização neste espaço.')
        if not task:
            messages.error(request, 'Ocorreu um erro ao criar a tarefa!')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Tarefa criada com sucesso!')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class TaskUpdateStatusView(View):

    def post(self, request, task_id):
        data = {
            'task_id': task_id,
            'status': request.POST.get('task_status_update'),
            'user': request.user,
        }

        task, code = TasksServices.update_status_task(data)
        if code == 403:
            return HttpResponseForbidden('Você tem apenas permissão de visualização neste espaço.')
        if not task:
            messages.error(request, 'Ocorreu um erro ao atualizar o status da tarefa!')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Status da tarefa atualizado com sucesso!')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class TaskUpdateView(View):

    def post(self, request, task_id):
        data = {
            'task_id': task_id,
            'title': request.POST.get('title_update'),
            'description': request.POST.get('description_update'),
            'priority': request.POST.get('priority_update'),
            'status': request.POST.get('status_update'),
            'due_date': request.POST.get('due_date_update'),
            'tag_ids': request.POST.getlist('tags_update'),
            'assignee_id': request.POST.get('assignee_update'),
            'user': request.user,
        }

        task, code = TasksServices.update_task(data)
        if code == 403:
            return HttpResponseForbidden('Você tem apenas permissão de visualização neste espaço.')
        if not task:
            messages.error(request, 'Ocorreu um erro ao atualizar a tarefa!')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Tarefa atualizada com sucesso!')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class TaskUDeleteView(View):

    def post(self, request, task_id):
        task, code = TasksServices.delete_task(task_id, request.user)
        if code == 403:
            return HttpResponseForbidden('Você tem apenas permissão de visualização neste espaço.')
        if not task:
            messages.error(request, 'Ocorreu um erro ao deletar a tarefa!')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Tarefa deletada com sucesso!')
        return safe_redirect_back(request, 'work-space')


# ---- Tags Views ----
@method_decorator(login_required, name='dispatch')
class TagCreateView(View):
    def post(self, request, work_space_id):
        tag, code = TasksServices.create_tag(
            work_space_id,
            request.user,
            request.POST.get('name'),
            request.POST.get('color'),
        )
        if code == 403:
            return HttpResponseForbidden('Você tem apenas permissão de visualização neste espaço.')
        if not tag:
            messages.error(request, 'Não foi possível criar a etiqueta.')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, f'Etiqueta "{tag.name}" criada com sucesso!')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class TagDeleteView(View):
    def post(self, request, tag_id):
        tag, code = TasksServices.delete_tag(tag_id, request.user)
        if code == 403:
            return HttpResponseForbidden('Você tem apenas permissão de visualização neste espaço.')
        if not tag:
            messages.error(request, 'Não foi possível remover a etiqueta.')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Etiqueta removida com sucesso!')
        return safe_redirect_back(request, 'work-space')


# ---- SubTasks JSON Views ----
@method_decorator(login_required, name='dispatch')
class SubTaskListCreateView(View):
    def get(self, request, task_id):
        task = TaskRepository.get_task_by_id(task_id)
        if not task or not WorkSpaceRepository.can_view(task.work_space, request.user):
            return JsonResponse({'error': 'Tarefa não encontrada.'}, status=404)
        return JsonResponse(_serialize_subtasks_summary(task.id))

    def post(self, request, task_id):
        title = request.POST.get('title')
        if not title and request.content_type == 'application/json':
            try:
                body = json.loads(request.body.decode('utf-8'))
                title = body.get('title')
            except (ValueError, UnicodeDecodeError):
                title = None

        subtask, code = TasksServices.create_subtask(task_id, request.user, title)
        if code == 403:
            return JsonResponse({'error': 'Sem permissão para editar.'}, status=403)
        if code == 404:
            return JsonResponse({'error': 'Tarefa não encontrada.'}, status=404)
        if not subtask:
            return JsonResponse({'error': 'Não foi possível criar a subtarefa.'}, status=400)
        return JsonResponse(_serialize_subtasks_summary(task_id), status=201)


@method_decorator(login_required, name='dispatch')
class SubTaskToggleView(View):
    def post(self, request, subtask_id):
        subtask = TaskRepository.get_subtask_by_id(subtask_id)
        if not subtask or not WorkSpaceRepository.can_view(subtask.task.work_space, request.user):
            return JsonResponse({'error': 'Subtarefa não encontrada.'}, status=404)
        if not WorkSpaceRepository.can_edit(subtask.task.work_space, request.user):
            return JsonResponse({'error': 'Sem permissão para editar.'}, status=403)
        TaskRepository.toggle_subtask(subtask)
        return JsonResponse(_serialize_subtasks_summary(subtask.task_id))


@method_decorator(login_required, name='dispatch')
class SubTaskDeleteView(View):
    def post(self, request, subtask_id):
        subtask = TaskRepository.get_subtask_by_id(subtask_id)
        if not subtask or not WorkSpaceRepository.can_view(subtask.task.work_space, request.user):
            return JsonResponse({'error': 'Subtarefa não encontrada.'}, status=404)
        if not WorkSpaceRepository.can_edit(subtask.task.work_space, request.user):
            return JsonResponse({'error': 'Sem permissão para editar.'}, status=403)
        TaskRepository.delete_subtask(subtask)
        return JsonResponse(_serialize_subtasks_summary(subtask.task_id))


# ---- Comments JSON Views (all workspace members can comment) ----
@method_decorator(login_required, name='dispatch')
class TaskCommentListCreateView(View):
    def get(self, request, task_id):
        task = TaskRepository.get_task_by_id(task_id)
        if not task or not WorkSpaceRepository.can_view(task.work_space, request.user):
            return JsonResponse({'error': 'Tarefa não encontrada.'}, status=404)
        return JsonResponse(_serialize_comments(task, request.user))

    def post(self, request, task_id):
        content = request.POST.get('content')
        if not content and request.content_type == 'application/json':
            try:
                body = json.loads(request.body.decode('utf-8'))
                content = body.get('content')
            except (ValueError, UnicodeDecodeError):
                content = None

        comment, code = TasksServices.create_comment(task_id, request.user, content)
        if code == 404:
            return JsonResponse({'error': 'Tarefa não encontrada.'}, status=404)
        if not comment:
            return JsonResponse({'error': 'Comentário inválido.'}, status=400)
        return JsonResponse(_serialize_comments(comment.task, request.user), status=201)


@method_decorator(login_required, name='dispatch')
class TaskCommentDeleteView(View):
    def post(self, request, comment_id):
        comment = TaskRepository.get_comment_by_id(comment_id)
        if not comment or not WorkSpaceRepository.can_view(comment.task.work_space, request.user):
            return JsonResponse({'error': 'Comentário não encontrado.'}, status=404)
        is_owner = WorkSpaceRepository.is_owner(comment.task.work_space, request.user)
        if comment.author_id != request.user.id and not is_owner:
            return JsonResponse({'error': 'Sem permissão para remover este comentário.'}, status=403)
        TaskRepository.delete_comment(comment)
        return JsonResponse(_serialize_comments(comment.task, request.user))


# ---- Export Views (CSV & Printable PDF Report) ----
@method_decorator(login_required, name='dispatch')
class TaskExportCSVView(View):
    def get(self, request, work_space_id):
        current_workspace = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=request.user)
        if not current_workspace:
            raise Http404("Espaço de trabalho não encontrado.")

        tasks = TaskRepository.get_all_workspace_tasks(work_space_id)
        filename = f"taskflow-{slugify(current_workspace.title) or work_space_id}.csv"

        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response, delimiter=';')
        writer.writerow([
            'Título',
            'Descrição',
            'Status',
            'Prioridade',
            'Responsável',
            'Prazo',
            'Etiquetas',
            'Subtarefas',
            'Criado em',
            'Concluído em',
        ])

        for t in tasks:
            tags_str = ', '.join(tag.name for tag in t.active_tags)
            subtasks_str = f"{t.subtasks_done}/{t.subtasks_total}" if t.subtasks_total else '-'
            assignee_str = (t.assignee.get_full_name() or t.assignee.username) if t.assignee else ''
            writer.writerow([
                t.title,
                t.description or '',
                t.get_status_display(),
                t.get_priority_display(),
                assignee_str,
                t.due_date.strftime('%d/%m/%Y') if t.due_date else '',
                tags_str,
                subtasks_str,
                t.created_at.strftime('%d/%m/%Y %H:%M'),
                t.completed_at.strftime('%d/%m/%Y %H:%M') if t.completed_at else '',
            ])

        return response


@method_decorator(login_required, name='dispatch')
class TaskExportPDFReportView(View):
    template_name = 'tasks/export_report.html'

    def get(self, request, work_space_id):
        current_workspace = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=request.user)
        if not current_workspace:
            raise Http404("Espaço de trabalho não encontrado.")

        tasks = list(TaskRepository.get_all_workspace_tasks(work_space_id))
        context = {
            'workspace': current_workspace,
            'tasks': tasks,
            'total_tasks': len(tasks),
            'done_count': sum(1 for t in tasks if t.status == 'Done'),
            'overdue_count': sum(1 for t in tasks if t.is_overdue),
        }
        return render(request, self.template_name, context)
