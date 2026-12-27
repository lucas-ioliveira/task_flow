import csv
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.utils.text import slugify
from django.views import View

from shared.utils import safe_redirect_back
from tasks.repository import TaskRepository
from tasks.service import TasksServices
from workspace.repository import WorkSpaceRepository


def _serialize_subtasks_summary(task_id, user):
    subtasks = list(TaskRepository.get_subtasks(task_id, user))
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


@method_decorator(login_required, name='dispatch')
class TasksListView(View):
    template_name = 'tasks/tasks.html'

    def get(self, request, work_space_id):
        current_workspace = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=request.user)
        if not current_workspace:
            raise Http404("Espaço de trabalho não encontrado.")

        work_space = WorkSpaceRepository.get_all_work_space(request.user)
        status = TaskRepository.get_status_choices()
        priority = TaskRepository.get_priority_choices()
        tags = TaskRepository.get_workspace_tags(work_space_id, request.user)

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
            'work_space_name': current_workspace.title,
            'work_space_id': current_workspace.id,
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
            'user': request.user,
        }
        task = TasksServices.create_task(data)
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

        task = TasksServices.update_status_task(data)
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
            'user': request.user,
        }

        task = TasksServices.update_task(data)
        if not task:
            messages.error(request, 'Ocorreu um erro ao atualizar a tarefa!')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Tarefa atualizada com sucesso!')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class TaskUDeleteView(View):

    def post(self, request, task_id):
        task = TasksServices.delete_task(task_id, request.user)
        if not task:
            messages.error(request, 'Ocorreu um erro ao deletar a tarefa!')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Tarefa deletada com sucesso!')
        return safe_redirect_back(request, 'work-space')


# ---- Tags Views ----
@method_decorator(login_required, name='dispatch')
class TagCreateView(View):
    def post(self, request, work_space_id):
        tag = TasksServices.create_tag(
            work_space_id,
            request.user,
            request.POST.get('name'),
            request.POST.get('color'),
        )
        if not tag:
            messages.error(request, 'Não foi possível criar a etiqueta.')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, f'Etiqueta "{tag.name}" criada com sucesso!')
        return safe_redirect_back(request, 'work-space')


@method_decorator(login_required, name='dispatch')
class TagDeleteView(View):
    def post(self, request, tag_id):
        tag = TasksServices.delete_tag(tag_id, request.user)
        if not tag:
            messages.error(request, 'Não foi possível remover a etiqueta.')
            return safe_redirect_back(request, 'work-space')
        messages.success(request, 'Etiqueta removida com sucesso!')
        return safe_redirect_back(request, 'work-space')


# ---- SubTasks JSON Views ----
@method_decorator(login_required, name='dispatch')
class SubTaskListCreateView(View):
    def get(self, request, task_id):
        task = TaskRepository.get_task_by_id(task_id, request.user)
        if not task:
            return JsonResponse({'error': 'Tarefa não encontrada.'}, status=404)
        return JsonResponse(_serialize_subtasks_summary(task.id, request.user))

    def post(self, request, task_id):
        title = request.POST.get('title')
        if not title and request.content_type == 'application/json':
            try:
                body = json.loads(request.body.decode('utf-8'))
                title = body.get('title')
            except (ValueError, UnicodeDecodeError):
                title = None

        subtask = TasksServices.create_subtask(task_id, request.user, title)
        if not subtask:
            return JsonResponse({'error': 'Não foi possível criar a subtarefa.'}, status=400)
        return JsonResponse(_serialize_subtasks_summary(task_id, request.user), status=201)


@method_decorator(login_required, name='dispatch')
class SubTaskToggleView(View):
    def post(self, request, subtask_id):
        subtask = TaskRepository.toggle_subtask(subtask_id, request.user)
        if not subtask:
            return JsonResponse({'error': 'Subtarefa não encontrada.'}, status=404)
        return JsonResponse(_serialize_subtasks_summary(subtask.task_id, request.user))


@method_decorator(login_required, name='dispatch')
class SubTaskDeleteView(View):
    def post(self, request, subtask_id):
        subtask = TaskRepository.delete_subtask(subtask_id, request.user)
        if not subtask:
            return JsonResponse({'error': 'Subtarefa não encontrada.'}, status=404)
        return JsonResponse(_serialize_subtasks_summary(subtask.task_id, request.user))


# ---- Export Views (CSV & Printable PDF Report) ----
@method_decorator(login_required, name='dispatch')
class TaskExportCSVView(View):
    def get(self, request, work_space_id):
        current_workspace = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=request.user)
        if not current_workspace:
            raise Http404("Espaço de trabalho não encontrado.")

        tasks = TaskRepository.get_all_workspace_tasks(work_space_id, request.user)
        filename = f"taskflow-{slugify(current_workspace.title) or work_space_id}.csv"

        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response, delimiter=';')
        writer.writerow([
            'Título',
            'Descrição',
            'Status',
            'Prioridade',
            'Prazo',
            'Etiquetas',
            'Subtarefas',
            'Criado em',
            'Concluído em',
        ])

        for t in tasks:
            tags_str = ', '.join(tag.name for tag in t.active_tags)
            subtasks_str = f"{t.subtasks_done}/{t.subtasks_total}" if t.subtasks_total else '-'
            writer.writerow([
                t.title,
                t.description or '',
                t.get_status_display(),
                t.get_priority_display(),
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

        tasks = list(TaskRepository.get_all_workspace_tasks(work_space_id, request.user))
        context = {
            'workspace': current_workspace,
            'tasks': tasks,
            'total_tasks': len(tasks),
            'done_count': sum(1 for t in tasks if t.status == 'Done'),
            'overdue_count': sum(1 for t in tasks if t.is_overdue),
        }
        return render(request, self.template_name, context)
