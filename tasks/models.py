from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from shared.models import Base
from workspace.models import WorkSpace


class Tag(Base):
    work_space = models.ForeignKey(
        WorkSpace,
        on_delete=models.CASCADE,
        related_name='tags',
        verbose_name='Espaço de trabalho',
    )
    name = models.CharField(max_length=50, verbose_name='Nome')
    color = models.CharField(max_length=7, default='#0284c7', verbose_name='Cor')

    class Meta:
        verbose_name = 'Etiqueta'
        verbose_name_plural = 'Etiquetas'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.work_space.title})"


class Task(Base):
    STATUS_CHOICES = (
        ('Done', 'Concluido'),
        ('To do', 'À fazer'),
        ('In progress', 'Andamento'),
        ('Paused', 'Pausado'),
    )
    PRIORITY_CHOICES = (
        ('Low', 'Baixa'),
        ('Medium', 'Média'),
        ('High', 'Alta'),
        ('Urgent', 'Urgente'),
    )
    user = models.ForeignKey(User, verbose_name='Usuário', on_delete=models.CASCADE)
    assignee = models.ForeignKey(
        User,
        verbose_name='Responsável',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks',
    )
    title = models.CharField(max_length=255, verbose_name='Título')
    description = models.TextField(verbose_name='Descrição', null=True, blank=True)
    work_space = models.ForeignKey(WorkSpace, on_delete=models.CASCADE)
    status = models.CharField(max_length=255, choices=STATUS_CHOICES)
    priority = models.CharField(max_length=50, choices=PRIORITY_CHOICES, default='Medium', verbose_name='Prioridade')
    due_date = models.DateField(verbose_name='Prazo de entrega', null=True, blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name='tasks', verbose_name='Etiquetas')
    completed_at = models.DateTimeField(verbose_name='Concluído em', null=True, blank=True)

    class Meta:
        verbose_name = 'Tarefa'
        verbose_name_plural = 'Tarefas'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.user}"

    @property
    def is_overdue(self):
        return bool(self.due_date and self.status != 'Done' and self.due_date < timezone.localdate())

    @property
    def is_due_today(self):
        return bool(self.due_date and self.status != 'Done' and self.due_date == timezone.localdate())

    @property
    def active_subtasks(self):
        return [st for st in self.subtasks.all() if st.active]

    @property
    def subtasks_total(self):
        return len(self.active_subtasks)

    @property
    def subtasks_done(self):
        return sum(1 for st in self.active_subtasks if st.is_completed)

    @property
    def active_tags(self):
        return [tag for tag in self.tags.all() if tag.active]


class SubTask(Base):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='subtasks',
        verbose_name='Tarefa',
    )
    title = models.CharField(max_length=255, verbose_name='Título')
    is_completed = models.BooleanField(default=False, verbose_name='Concluída')

    class Meta:
        verbose_name = 'Subtarefa'
        verbose_name_plural = 'Subtarefas'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.title} ({'OK' if self.is_completed else 'Pendente'})"


class TaskComment(Base):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Tarefa',
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='task_comments',
        verbose_name='Autor',
    )
    content = models.TextField(verbose_name='Comentário')

    class Meta:
        verbose_name = 'Comentário'
        verbose_name_plural = 'Comentários'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.author.username} em {self.task.title}"
