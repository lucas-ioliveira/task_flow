import logging

from django.db import DatabaseError
from django.db.models import Count
from django.utils import timezone

from tasks.models import SubTask, Tag, Task

logger = logging.getLogger(__name__)


class TaskRepository:
    @staticmethod
    def get_tasks_by_status(work_space_id=None, user=None, status=None):
        filters = {
            'user': user,
            'active': True,
            'status': status,
            'work_space__active': True,
        }

        if work_space_id:
            filters['work_space_id'] = work_space_id

        return (
            Task.objects.filter(**filters)
            .select_related('work_space')
            .prefetch_related('tags', 'subtasks')
            .order_by('created_at')
        )

    @staticmethod
    def get_all_workspace_tasks(work_space_id, user):
        return (
            Task.objects.filter(
                work_space_id=work_space_id,
                user=user,
                active=True,
                work_space__active=True,
            )
            .select_related('work_space')
            .prefetch_related('tags', 'subtasks')
            .order_by('due_date', 'created_at')
        )

    @staticmethod
    def get_task_counts_by_status(user):
        rows = (
            Task.objects.filter(user=user, active=True, work_space__active=True)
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
        base_qs = Task.objects.filter(
            user=user,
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
    def get_task_by_id(task_id, user):
        return (
            Task.objects.filter(
                id=task_id,
                user=user,
                active=True,
                work_space__active=True,
            )
            .select_related('work_space')
            .prefetch_related('tags', 'subtasks')
            .first()
        )

    @staticmethod
    def create_task(work_space_id, title, description, status, priority, user, due_date=None, tag_ids=None, completed_at=None):
        try:
            task = Task.objects.create(
                work_space_id=work_space_id,
                title=title,
                description=description,
                status=status,
                priority=priority,
                user=user,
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
    def update_status_task(task_id, user, status, completed_at=None):
        task = TaskRepository.get_task_by_id(task_id, user)
        if not task:
            return None
        try:
            task.status = status
            task.completed_at = completed_at
            task.save(update_fields=['status', 'completed_at', 'updated_at'])
            return task
        except DatabaseError:
            logger.exception("Erro ao atualizar status da tarefa %s", task_id)
            return None

    @staticmethod
    def update_task(task_id, user, title, description, priority, status, due_date=None, tag_ids=None, completed_at=None):
        task = TaskRepository.get_task_by_id(task_id, user)
        if not task:
            return None
        try:
            task.title = title
            task.description = description
            task.priority = priority
            task.status = status
            task.due_date = due_date
            task.completed_at = completed_at
            task.save(
                update_fields=[
                    'title',
                    'description',
                    'priority',
                    'status',
                    'due_date',
                    'completed_at',
                    'updated_at',
                ]
            )
            if tag_ids is not None:
                valid_tags = Tag.objects.filter(id__in=tag_ids, work_space_id=task.work_space_id, active=True)
                task.tags.set(valid_tags)
            return task
        except DatabaseError:
            logger.exception("Erro ao atualizar tarefa %s", task_id)
            return None

    @staticmethod
    def delete_task(task_id, user):
        task = TaskRepository.get_task_by_id(task_id, user)
        if not task:
            return None
        try:
            task.active = False
            task.save(update_fields=['active', 'updated_at'])
            return task
        except DatabaseError:
            logger.exception("Erro ao deletar tarefa %s", task_id)
            return None

    @staticmethod
    def get_tasks_grouped_by_priority(user):
        return (
            Task.objects.filter(
                user=user,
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
        """Retorna a contagem de tarefas por Workspace"""
        return (
            Task.objects.filter(
                user=user,
                active=True,
                work_space__active=True,
            )
            .values('work_space__title')
            .annotate(total=Count('id'))
            .order_by('-total')
        )

    # ---- Tags ----
    @staticmethod
    def get_workspace_tags(work_space_id, user):
        return Tag.objects.filter(
            work_space_id=work_space_id,
            work_space__user=user,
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
    def delete_tag(tag_id, user):
        tag = Tag.objects.filter(id=tag_id, work_space__user=user, active=True).first()
        if not tag:
            return None
        try:
            tag.active = False
            tag.save(update_fields=['active', 'updated_at'])
            return tag
        except DatabaseError:
            logger.exception("Erro ao deletar tag %s", tag_id)
            return None

    # ---- SubTasks ----
    @staticmethod
    def get_subtasks(task_id, user):
        return SubTask.objects.filter(
            task_id=task_id,
            task__user=user,
            task__active=True,
            active=True,
        ).order_by('created_at')

    @staticmethod
    def create_subtask(task, title):
        try:
            return SubTask.objects.create(task=task, title=title)
        except DatabaseError:
            logger.exception("Erro ao criar subtarefa na task %s", task.id)
            return None

    @staticmethod
    def toggle_subtask(subtask_id, user):
        subtask = SubTask.objects.select_related('task').filter(
            id=subtask_id,
            task__user=user,
            task__active=True,
            active=True,
        ).first()
        if not subtask:
            return None
        try:
            subtask.is_completed = not subtask.is_completed
            subtask.save(update_fields=['is_completed', 'updated_at'])
            return subtask
        except DatabaseError:
            logger.exception("Erro ao alternar subtarefa %s", subtask_id)
            return None

    @staticmethod
    def delete_subtask(subtask_id, user):
        subtask = SubTask.objects.select_related('task').filter(
            id=subtask_id,
            task__user=user,
            task__active=True,
            active=True,
        ).first()
        if not subtask:
            return None
        try:
            subtask.active = False
            subtask.save(update_fields=['active', 'updated_at'])
            return subtask
        except DatabaseError:
            logger.exception("Erro ao deletar subtarefa %s", subtask_id)
            return None
