import json

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.views import View

from tasks.repository import TaskRepository


@method_decorator(login_required, name='dispatch')
class DashboardView(View):
    template_name = 'dashboard/dashboard.html'

    def get(self, request):
        user = request.user

        status_counts = TaskRepository.get_task_counts_by_status(user)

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
            'priority_labels': json.dumps(priority_labels),
            'priority_values': json.dumps(priority_values),
            'workspace_labels': json.dumps(workspace_labels),
            'workspace_values': json.dumps(workspace_values),
        }
        return render(request, self.template_name, context)
