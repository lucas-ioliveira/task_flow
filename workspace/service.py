from workspace.repository import WorkSpaceRepository


class WorkSpaceService:
    @staticmethod
    def create_work_space(data):
        title = (data.get('title') or '').strip()
        user = data.get('user')
        if not title or not user:
            return None
        return WorkSpaceRepository.create_work_space(title, user)

    @staticmethod
    def update_work_space(data):
        work_space_id = data.get('work_space_id')
        title = (data.get('title') or '').strip()
        user = data.get('user')
        if not work_space_id or not title or not user:
            return None
        return WorkSpaceRepository.update_work_space(work_space_id, title, user)

    @staticmethod
    def delete_work_space(work_space_id, user):
        if not work_space_id or not user:
            return None
        return WorkSpaceRepository.delete_work_space_by_id(work_space_id, user)
