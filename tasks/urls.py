from django.urls import path

from tasks.views import (
    SubTaskDeleteView,
    SubTaskListCreateView,
    SubTaskToggleView,
    TagCreateView,
    TagDeleteView,
    TaskCommentDeleteView,
    TaskCommentListCreateView,
    TaskCreateView,
    TaskExportCSVView,
    TaskExportPDFReportView,
    TasksListView,
    TaskUDeleteView,
    TaskUpdateStatusView,
    TaskUpdateView,
)

urlpatterns = [
    path('<int:work_space_id>/', TasksListView.as_view(), name='tasks'),
    path('create/', TaskCreateView.as_view(), name='task-create'),
    path('<int:task_id>/status/update/', TaskUpdateStatusView.as_view(), name='task-update-status'),
    path('<int:task_id>/update/', TaskUpdateView.as_view(), name='task-update'),
    path('<int:task_id>/delete/', TaskUDeleteView.as_view(), name='task-delete'),
    # Tags
    path('<int:work_space_id>/tags/create/', TagCreateView.as_view(), name='tag-create'),
    path('tags/<int:tag_id>/delete/', TagDeleteView.as_view(), name='tag-delete'),
    # SubTasks (JSON)
    path('<int:task_id>/subtasks/', SubTaskListCreateView.as_view(), name='subtask-list-create'),
    path('subtasks/<int:subtask_id>/toggle/', SubTaskToggleView.as_view(), name='subtask-toggle'),
    path('subtasks/<int:subtask_id>/delete/', SubTaskDeleteView.as_view(), name='subtask-delete'),
    # Comments (JSON)
    path('<int:task_id>/comments/', TaskCommentListCreateView.as_view(), name='comment-list-create'),
    path('comments/<int:comment_id>/delete/', TaskCommentDeleteView.as_view(), name='comment-delete'),
    # Export
    path('<int:work_space_id>/export/csv/', TaskExportCSVView.as_view(), name='tasks-export-csv'),
    path('<int:work_space_id>/export/pdf/', TaskExportPDFReportView.as_view(), name='tasks-export-pdf'),
]
