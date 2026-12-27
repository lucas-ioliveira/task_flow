import logging

from django.db import DatabaseError
from django.db.models import Count
from django.utils import timezone

from tasks.models import SubTask, Tag, Task, TaskComment
from workspace.repository import WorkSpaceRepository

logger = logging.getLogger(__name__)


class TaskRepository:
    @staticmethod
    def _accessible_workspace_ids(user):
        return WorkSpaceRepository.get_all_work_space(user).values_list('id', flat=True)

    @staticmethod
    def get_tasks_by_status(work_space_id=None, user=None, status=None):
        filters = {
            'active': True,
            'status': status,
            'work_space__active': True,
        }

        if work_space_id:
            filters['work_space_id'] = work_space_id
        elif user is not None:
            filters['work_space_id__in'] = TaskRepository._accessible_workspace_ids(user)

        return (
            Task.objects.filter(**filters)
            .select_related('work_space', 'assignee', 'user')
            .prefetch_related('tags', 'subtasks')
            .order_by('created_at')
        )

    @staticmethod
    def get_all_workspace_tasks(work_space_id):
        return (
            Task.objects.filter(
                work_space_id=work_space_id,
                active=True,
                work_space__active=True,
            )
            .select_related('work_space', 'assignee', 'user')
            .prefetch_related('tags', 'subtasks')
            .order_by('due_date', 'created_at')
        )

    @staticmethod
    def get_task_counts_by_status(user):
        ws_ids = TaskRepository._accessible_workspace_ids(user)
        rows = (
            Task.objects.filter(work_space_id__in=ws_ids, active=True, work_space__active=True)
            .values('status')
            .annotate(total=Count('id'))
        )
        counts = {
            'Done': 0,
            'To do': 0,
            'In progress': 0,
            'Paused': 0,
        }
        for row in rows:
            if row['status'] in counts:
                counts[row['status']] = row['total']
        return counts

    @staticmethod
    def get_overdue_and_today_counts(user):
        today = timezone.localdate()
        ws_ids = TaskRepository._accessible_workspace_ids(user)
        base_qs = Task.objects.filter(
            work_space_id__in=ws_ids,
            active=True,
            work_space__active=True,
            due_date__isnull=False,
        ).exclude(status='Done')
        return {
            'overdue': base_qs.filter(due_date__lt=today).count(),
            'due_today': base_qs.filter(due_date=today).count(),
        }

    @staticmethod
    def get_status_choices():
        return Task.STATUS_CHOICES

    @staticmethod
    def get_priority_choices():
        return Task.PRIORITY_CHOICES

    @staticmethod
    def get_task_by_id(task_id):
        return (
            Task.objects.filter(
                id=task_id,
                active=True,
                work_space__active=True,
            )
            .select_related('work_space', 'assignee', 'user')
            .prefetch_related('tags', 'subtasks')
            .first()
        )

    @staticmethod
    def create_task(
        work_space_id,
        title,
        description,
        status,
        priority,
        user,
        due_date=None,
        tag_ids=None,
        assignee=None,
        completed_at=None,
    ):
        try:
            task = Task.objects.create(
                work_space_id=work_space_id,
                title=title,
                description=description,
                status=status,
                priority=priority,
                user=user,
                assignee=assignee,
                due_date=due_date,
                completed_at=completed_at,
            )
            if tag_ids:
                valid_tags = Tag.objects.filter(id__in=tag_ids, work_space_id=work_space_id, active=True)
                task.tags.set(valid_tags)
            return task
        except DatabaseError:
            logger.exception("Erro ao criar tarefa no workspace %s", work_space_id)
            return None

    @staticmethod
    def update_status_task(task, status, completed_at=None):
        try:
            task.status = status
            task.completed_at = completed_at
            task.save(update_fields=['status', 'completed_at', 'updated_at'])
            return task
        except DatabaseError:
            logger.exception("Erro ao atualizar status da tarefa %s", task.id)
            return None

    @staticmethod
    def update_task(task, title, description, priority, status, due_date=None, tag_ids=None, assignee=None, completed_at=None):
        try:
            task.title = title
            task.description = description
            task.priority = priority
            task.status = status
            task.due_date = due_date
            task.assignee = assignee
            task.completed_at = completed_at
            task.save(
                update_fields=[
                    'title',
                    'description',
                    'priority',
                    'status',
                    'due_date',
                    'assignee',
                    'completed_at',
                    'updated_at',
                ]
            )
            if tag_ids is not None:
                valid_tags = Tag.objects.filter(id__in=tag_ids, work_space_id=task.work_space_id, active=True)
                task.tags.set(valid_tags)
            return task
        except DatabaseError:
            logger.exception("Erro ao atualizar tarefa %s", task.id)
            return None

    @staticmethod
    def delete_task(task):
        try:
            task.active = False
            task.save(update_fields=['active', 'updated_at'])
            return task
        except DatabaseError:
            logger.exception("Erro ao deletar tarefa %s", task.id)
            return None

    @staticmethod
    def get_tasks_grouped_by_priority(user):
        ws_ids = TaskRepository._accessible_workspace_ids(user)
        return (
            Task.objects.filter(
                work_space_id__in=ws_ids,
                active=True,
                work_space__active=True,
            )
            .exclude(status='Done')
            .values('priority')
            .annotate(total=Count('id'))
            .order_by('-total')
        )

    @staticmethod
    def get_tasks_grouped_by_workspace(user):
        ws_ids = TaskRepository._accessible_workspace_ids(user)
        return (
            Task.objects.filter(
                work_space_id__in=ws_ids,
                active=True,
                work_space__active=True,
            )
            .values('work_space__title')
            .annotate(total=Count('id'))
            .order_by('-total')
        )

    # ---- Tags ----
    @staticmethod
    def get_workspace_tags(work_space_id):
        return Tag.objects.filter(
            work_space_id=work_space_id,
            work_space__active=True,
            active=True,
        ).order_by('name')

    @staticmethod
    def create_tag(work_space_id, name, color):
        try:
            return Tag.objects.create(work_space_id=work_space_id, name=name, color=color)
        except DatabaseError:
            logger.exception("Erro ao criar tag no workspace %s", work_space_id)
            return None

    @staticmethod
    def get_tag_by_id(tag_id):
        return Tag.objects.select_related('work_space').filter(id=tag_id, active=True).first()

    @staticmethod
    def delete_tag(tag):
        try:
            tag.active = False
            tag.save(update_fields=['active', 'updated_at'])
            return tag
        except DatabaseError:
            logger.exception("Erro ao deletar tag %s", tag.id)
            return None

    # ---- SubTasks ----
    @staticmethod
    def get_subtasks(task_id):
        return SubTask.objects.filter(
            task_id=task_id,
            task__active=True,
            active=True,
        ).order_by('created_at')

    @staticmethod
    def get_subtask_by_id(subtask_id):
        return (
            SubTask.objects.select_related('task__work_space')
            .filter(id=subtask_id, task__active=True, active=True)
            .first()
        )

    @staticmethod
    def create_subtask(task, title):
        try:
            return SubTask.objects.create(task=task, title=title)
        except DatabaseError:
            logger.exception("Erro ao criar subtarefa na task %s", task.id)
            return None

    @staticmethod
    def toggle_subtask(subtask):
        try:
            subtask.is_completed = not subtask.is_completed
            subtask.save(update_fields=['is_completed', 'updated_at'])
            return subtask
        except DatabaseError:
            logger.exception("Erro ao alternar subtarefa %s", subtask.id)
            return None

    @staticmethod
    def delete_subtask(subtask):
        try:
            subtask.active = False
            subtask.save(update_fields=['active', 'updated_at'])
            return subtask
        except DatabaseError:
            logger.exception("Erro ao deletar subtarefa %s", subtask.id)
            return None

    # ---- Comments ----
    @staticmethod
    def get_comments(task_id):
        return (
            TaskComment.objects.filter(task_id=task_id, task__active=True, active=True)
            .select_related('author')
            .order_by('created_at')
        )

    @staticmethod
    def get_comment_by_id(comment_id):
        return (
            TaskComment.objects.select_related('task__work_space', 'author')
            .filter(id=comment_id, task__active=True, active=True)
            .first()
        )

    @staticmethod
    def create_comment(task, author, content):
        try:
            return TaskComment.objects.create(task=task, author=author, content=content)
        except DatabaseError:
            logger.exception("Erro ao criar comentário na task %s", task.id)
            return None

    @staticmethod
    def delete_comment(comment):
        try:
            comment.active = False
            comment.save(update_fields=['active', 'updated_at'])
            return comment
        except DatabaseError:
            logger.exception("Erro ao deletar comentário %s", comment.id)
            return None
