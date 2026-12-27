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


def _resolve_assignee(work_space, raw_assignee_id):
    raw_assignee_id = (str(raw_assignee_id or '')).strip()
    if not raw_assignee_id:
        return None
    try:
        assignee_id = int(raw_assignee_id)
    except ValueError:
        return None
    participants = WorkSpaceRepository.get_workspace_participants(work_space)
    return next((p for p in participants if p.id == assignee_id), None)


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
            return None, 400
        if status not in VALID_STATUSES or priority not in VALID_PRIORITIES:
            return None, 400

        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        if not work_space:
            return None, 404
        if not WorkSpaceRepository.can_edit(work_space, user):
            return None, 403

        assignee = _resolve_assignee(work_space, data.get('assignee_id'))
        completed_at = timezone.now() if status == 'Done' else None
        task = TaskRepository.create_task(
            work_space.id,
            title,
            description,
            status,
            priority,
            user,
            due_date=due_date,
            tag_ids=tag_ids,
            assignee=assignee,
            completed_at=completed_at,
        )
        return task, 201 if task else 500

    @staticmethod
    def update_status_task(data):
        task_id = data.get('task_id')
        status = data.get('status')
        user = data.get('user')

        if not task_id or not user or status not in VALID_STATUSES:
            return None, 400

        task = TaskRepository.get_task_by_id(task_id)
        if not task or not WorkSpaceRepository.can_view(task.work_space, user):
            return None, 404
        if not WorkSpaceRepository.can_edit(task.work_space, user):
            return None, 403

        completed_at = timezone.now() if status == 'Done' else None
        updated = TaskRepository.update_status_task(task, status, completed_at=completed_at)
        return updated, 200 if updated else 500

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
            return None, 400
        if status not in VALID_STATUSES or priority not in VALID_PRIORITIES:
            return None, 400

        task = TaskRepository.get_task_by_id(task_id)
        if not task or not WorkSpaceRepository.can_view(task.work_space, user):
            return None, 404
        if not WorkSpaceRepository.can_edit(task.work_space, user):
            return None, 403

        assignee = _resolve_assignee(task.work_space, data.get('assignee_id'))
        completed_at = timezone.now() if status == 'Done' else None
        updated = TaskRepository.update_task(
            task,
            title,
            description,
            priority,
            status,
            due_date=due_date,
            tag_ids=tag_ids,
            assignee=assignee,
            completed_at=completed_at,
        )
        return updated, 200 if updated else 500

    @staticmethod
    def delete_task(task_id, user):
        if not task_id or not user:
            return None, 400
        task = TaskRepository.get_task_by_id(task_id)
        if not task or not WorkSpaceRepository.can_view(task.work_space, user):
            return None, 404
        if not WorkSpaceRepository.can_edit(task.work_space, user):
            return None, 403
        deleted = TaskRepository.delete_task(task)
        return deleted, 200 if deleted else 500

    @staticmethod
    def create_tag(work_space_id, user, name, color):
        name = (name or '').strip()
        color = (color or '#0284c7').strip()
        if not name or not user or not HEX_COLOR_RE.match(color):
            return None, 400
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        if not work_space:
            return None, 404
        if not WorkSpaceRepository.can_edit(work_space, user):
            return None, 403
        tag = TaskRepository.create_tag(work_space.id, name, color)
        return tag, 201 if tag else 500

    @staticmethod
    def delete_tag(tag_id, user):
        if not tag_id or not user:
            return None, 400
        tag = TaskRepository.get_tag_by_id(tag_id)
        if not tag or not WorkSpaceRepository.can_view(tag.work_space, user):
            return None, 404
        if not WorkSpaceRepository.can_edit(tag.work_space, user):
            return None, 403
        deleted = TaskRepository.delete_tag(tag)
        return deleted, 200 if deleted else 500

    @staticmethod
    def create_subtask(task_id, user, title):
        title = (title or '').strip()
        if not title or not user:
            return None, 400
        task = TaskRepository.get_task_by_id(task_id)
        if not task or not WorkSpaceRepository.can_view(task.work_space, user):
            return None, 404
        if not WorkSpaceRepository.can_edit(task.work_space, user):
            return None, 403
        subtask = TaskRepository.create_subtask(task, title)
        return subtask, 201 if subtask else 500

    @staticmethod
    def create_comment(task_id, user, content):
        content = (content or '').strip()
        if not content or not user:
            return None, 400
        task = TaskRepository.get_task_by_id(task_id)
        if not task or not WorkSpaceRepository.can_view(task.work_space, user):
            return None, 404
        comment = TaskRepository.create_comment(task, user, content)
        return comment, 201 if comment else 500
