import logging

from django.db import DatabaseError

from workspace.models import WorkSpace

logger = logging.getLogger(__name__)


class WorkSpaceRepository:
    @staticmethod
    def get_all_work_space(user):
        return WorkSpace.objects.filter(user=user, active=True).order_by('created_at')

    @staticmethod
    def get_work_space_by_id(work_space_id, user=None):
        filters = {'id': work_space_id, 'active': True}
        if user is not None:
            filters['user'] = user
        return WorkSpace.objects.filter(**filters).first()

    @staticmethod
    def get_work_space_title_by_id(work_space_id, user=None):
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        return work_space.title if work_space else None

    @staticmethod
    def create_work_space(title, user):
        try:
            return WorkSpace.objects.create(title=title, user=user)
        except DatabaseError:
            logger.exception("Erro ao criar workspace para o usuário %s", user)
            return None

    @staticmethod
    def update_work_space(work_space_id, title, user):
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        if not work_space:
            return None
        try:
            work_space.title = title
            work_space.save(update_fields=['title', 'updated_at'])
            return work_space
        except DatabaseError:
            logger.exception("Erro ao atualizar workspace %s", work_space_id)
            return None

    @staticmethod
    def delete_work_space_by_id(work_space_id, user):
        work_space = WorkSpaceRepository.get_work_space_by_id(work_space_id, user=user)
        if not work_space:
            return None
        try:
            work_space.active = False
            work_space.save(update_fields=['active', 'updated_at'])
            return work_space
        except DatabaseError:
            logger.exception("Erro ao deletar workspace %s", work_space_id)
            return None
