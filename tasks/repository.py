import logging

from django.db import DatabaseError
from django.db.models import Count

from tasks.models import Task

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
            .order_by('created_at')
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
    def get_status_choices():
        return Task.STATUS_CHOICES

    @staticmethod
    def get_priority_choices():
        return Task.PRIORITY_CHOICES

    @staticmethod
    def get_task_by_id(task_id, user):
        return Task.objects.filter(
            id=task_id,
            user=user,
            active=True,
            work_space__active=True,
        ).first()

    @staticmethod
    def create_task(work_space_id, title, description, status, priority, user, completed_at=None):
        try:
            return Task.objects.create(
                work_space_id=work_space_id,
                title=title,
                description=description,
                status=status,
                priority=priority,
                user=user,
                completed_at=completed_at,
            )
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
    def update_task(task_id, user, title, description, priority, status, completed_at=None):
        task = TaskRepository.get_task_by_id(task_id, user)
        if not task:
            return None
        try:
            task.title = title
            task.description = description
            task.priority = priority
            task.status = status
            task.completed_at = completed_at
            task.save(update_fields=['title', 'description', 'priority', 'status', 'completed_at', 'updated_at'])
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
