from django.utils import timezone

from tasks.models import Task
from tasks.repository import TaskRepository
from workspace.repository import WorkSpaceRepository

VALID_STATUSES = {choice[0] for choice in Task.STATUS_CHOICES}
VALID_PRIORITIES = {choice[0] for choice in Task.PRIORITY_CHOICES}


class TasksServices:
    @staticmethod
    def create_task(data):
        work_space_id = data.get('work_space_id')
        title = (data.get('title') or '').strip()
        description = (data.get('description') or '').strip()
        status = data.get('status')
        priority = data.get('priority') or 'Medium'
        user = data.get('user')

        if not all([work_space_id, title, user]):
            return None
        if status not in VALID_STATUSES or priority not in VALID_PRIORITIES:
            return None

        # Garante que o workspace pertence ao usuário e está ativo
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        if not work_space:
            return None

        completed_at = timezone.now() if status == 'Done' else None
        return TaskRepository.create_task(
            work_space.id, title, description, status, priority, user, completed_at=completed_at
        )

    @staticmethod
    def update_status_task(data):
        task_id = data.get('task_id')
        status = data.get('status')
        user = data.get('user')

        if not task_id or not user or status not in VALID_STATUSES:
            return None

        completed_at = timezone.now() if status == 'Done' else None
        return TaskRepository.update_status_task(task_id, user, status, completed_at=completed_at)

    @staticmethod
    def update_task(data):
        task_id = data.get('task_id')
        title = (data.get('title') or '').strip()
        description = (data.get('description') or '').strip()
        priority = data.get('priority')
        status = data.get('status')
        user = data.get('user')

        if not all([task_id, title, user]):
            return None
        if status not in VALID_STATUSES or priority not in VALID_PRIORITIES:
            return None

        completed_at = timezone.now() if status == 'Done' else None
        return TaskRepository.update_task(
            task_id, user, title, description, priority, status, completed_at=completed_at
        )

    @staticmethod
    def delete_task(task_id, user):
        if not task_id or not user:
            return None
        return TaskRepository.delete_task(task_id, user)
