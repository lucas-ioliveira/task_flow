import json

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View

from tasks.models import Task
from tasks.repository import TaskRepository
from workspace.repository import WorkSpaceRepository


@method_decorator(login_required, name='dispatch')
class DashboardView(View):
    template_name = 'dashboard/dashboard.html'

    def get(self, request):
        user = request.user

        status_counts = TaskRepository.get_task_counts_by_status(user)
        due_counts = TaskRepository.get_overdue_and_today_counts(user)
        pending_invites_count = WorkSpaceRepository.get_pending_invites_for_user(user).count()

        priority_data = TaskRepository.get_tasks_grouped_by_priority(user)
        priority_labels = [item['priority'] for item in priority_data]
        priority_values = [item['total'] for item in priority_data]

        workspace_data = TaskRepository.get_tasks_grouped_by_workspace(user)
        workspace_labels = [item['work_space__title'] for item in workspace_data]
        workspace_values = [item['total'] for item in workspace_data]

        context = {
            'done_count': status_counts['Done'],
            'todo_count': status_counts['To do'],
            'in_progress_count': status_counts['In progress'],
            'paused_count': status_counts['Paused'],
            'overdue_count': due_counts['overdue'],
            'due_today_count': due_counts['due_today'],
            'pending_invites_count': pending_invites_count,
            'priority_labels': json.dumps(priority_labels),
            'priority_values': json.dumps(priority_values),
            'workspace_labels': json.dumps(workspace_labels),
            'workspace_values': json.dumps(workspace_values),
        }
        return render(request, self.template_name, context)


@method_decorator(login_required, name='dispatch')
class GlobalSearchView(View):
    """JSON search endpoint powering the Ctrl+K Command Palette across owned & shared workspaces."""

    def get(self, request):
        query = (request.GET.get('q') or '').strip()

        ws_qs = WorkSpaceRepository.get_all_work_space(request.user)
        accessible_ids = ws_qs.values_list('id', flat=True)
        task_qs = Task.objects.filter(
            work_space_id__in=accessible_ids,
            active=True,
            work_space__active=True,
        ).select_related('work_space')

        if query:
            ws_qs = ws_qs.filter(title__icontains=query)
            task_qs = task_qs.filter(Q(title__icontains=query) | Q(description__icontains=query))

        workspaces = [
            {
                'id': ws.id,
                'title': ws.title,
                'url': reverse('tasks', args=[ws.id]),
            }
            for ws in ws_qs.order_by('-created_at')[:6]
        ]

        tasks = [
            {
                'id': t.id,
                'title': t.title,
                'status': t.get_status_display(),
                'priority': t.priority,
                'workspace': t.work_space.title,
                'url': reverse('tasks', args=[t.work_space_id]),
            }
            for t in task_qs.order_by('-updated_at')[:8]
        ]

        return JsonResponse({'workspaces': workspaces, 'tasks': tasks})
