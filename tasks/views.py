from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.views import View

from shared.utils import safe_redirect_back
from tasks.repository import TaskRepository
from tasks.service import TasksServices
from workspace.repository import WorkSpaceRepository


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

        done = TaskRepository.get_tasks_by_status(work_space_id, request.user, 'Done')
        todo = TaskRepository.get_tasks_by_status(work_space_id, request.user, 'To do')
        in_progress = TaskRepository.get_tasks_by_status(work_space_id, request.user, 'In progress')
        paused = TaskRepository.get_tasks_by_status(work_space_id, request.user, 'Paused')

        context = {
            'work_space': work_space,
            'work_space_name': current_workspace.title,
            'work_space_id': current_workspace.id,
            'status': status,
            'priority': priority,
            'done': done,
            'todo': todo,
            'in_progress': in_progress,
            'paused': paused,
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
