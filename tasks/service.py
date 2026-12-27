import re

from django.utils import timezone
from django.utils.dateparse import parse_date

from tasks.models import Task
from tasks.repository import TaskRepository
from workspace.repository import WorkSpaceRepository

VALID_STATUSES = {choice[0] for choice in Task.STATUS_CHOICES}
VALID_PRIORITIES = {choice[0] for choice in Task.PRIORITY_CHOICES}
HEX_COLOR_RE = re.compile(r'^#[0-9a-fA-F]{6}$')


def _parse_optional_date(raw_value):
    raw_value = (raw_value or '').strip()
    if not raw_value:
        return None
    return parse_date(raw_value)


def _parse_tag_ids(raw_ids):
    if raw_ids is None:
        return []
    result = []
    for item in raw_ids:
        try:
            result.append(int(item))
        except (TypeError, ValueError):
            continue
    return result


class TasksServices:
    @staticmethod
    def create_task(data):
        work_space_id = data.get('work_space_id')
        title = (data.get('title') or '').strip()
        description = (data.get('description') or '').strip()
        status = data.get('status')
        priority = data.get('priority') or 'Medium'
        user = data.get('user')
        due_date = _parse_optional_date(data.get('due_date'))
        tag_ids = _parse_tag_ids(data.get('tag_ids'))

        if not all([work_space_id, title, user]):
            return None
        if status not in VALID_STATUSES or priority not in VALID_PRIORITIES:
            return None

        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        if not work_space:
            return None

        completed_at = timezone.now() if status == 'Done' else None
        return TaskRepository.create_task(
            work_space.id,
            title,
            description,
            status,
            priority,
            user,
            due_date=due_date,
            tag_ids=tag_ids,
            completed_at=completed_at,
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
        due_date = _parse_optional_date(data.get('due_date'))
        tag_ids = _parse_tag_ids(data.get('tag_ids')) if 'tag_ids' in data else None

        if not all([task_id, title, user]):
            return None
        if status not in VALID_STATUSES or priority not in VALID_PRIORITIES:
            return None

        completed_at = timezone.now() if status == 'Done' else None
        return TaskRepository.update_task(
            task_id,
            user,
            title,
            description,
            priority,
            status,
            due_date=due_date,
            tag_ids=tag_ids,
            completed_at=completed_at,
        )

    @staticmethod
    def delete_task(task_id, user):
        if not task_id or not user:
            return None
        return TaskRepository.delete_task(task_id, user)

    @staticmethod
    def create_tag(work_space_id, user, name, color):
        name = (name or '').strip()
        color = (color or '#0284c7').strip()
        if not name or not user or not HEX_COLOR_RE.match(color):
            return None
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        if not work_space:
            return None
        return TaskRepository.create_tag(work_space.id, name, color)

    @staticmethod
    def delete_tag(tag_id, user):
        if not tag_id or not user:
            return None
        return TaskRepository.delete_tag(tag_id, user)

    @staticmethod
    def create_subtask(task_id, user, title):
        title = (title or '').strip()
        if not title or not user:
            return None
        task = TaskRepository.get_task_by_id(task_id, user)
        if not task:
            return None
        return TaskRepository.create_subtask(task, title)
