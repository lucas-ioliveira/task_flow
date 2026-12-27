from django.contrib.auth.models import User
from django.db import models

from shared.models import Base


class WorkSpace(Base):
    user = models.ForeignKey(User, verbose_name='usuário', on_delete=models.CASCADE)
    title = models.CharField(verbose_name='Título', max_length=255)

    class Meta:
        verbose_name = 'Espaço de trabalho'
        verbose_name_plural = 'Espaços de trabalhos'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.user}"


class WorkspaceMember(Base):
    ROLE_OWNER = 'owner'
    ROLE_EDITOR = 'editor'
    ROLE_VIEWER = 'viewer'

    ROLE_CHOICES = (
        (ROLE_OWNER, 'Dono'),
        (ROLE_EDITOR, 'Editor'),
        (ROLE_VIEWER, 'Visualizador'),
    )

    work_space = models.ForeignKey(
        WorkSpace,
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name='Espaço de trabalho',
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='workspace_memberships',
        verbose_name='Usuário',
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_EDITOR, verbose_name='Papel')
    invited_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_memberships',
        verbose_name='Convidado por',
    )

    class Meta:
        verbose_name = 'Membro do Espaço'
        verbose_name_plural = 'Membros dos Espaços'
        unique_together = ('work_space', 'user')
        ordering = ['created_at']

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()}) - {self.work_space.title}"


class WorkspaceInvite(Base):
    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_DECLINED = 'declined'

    STATUS_CHOICES = (
        (STATUS_PENDING, 'Pendente'),
        (STATUS_ACCEPTED, 'Aceito'),
        (STATUS_DECLINED, 'Recusado'),
    )

    INVITE_ROLE_CHOICES = (
        (WorkspaceMember.ROLE_EDITOR, 'Editor'),
        (WorkspaceMember.ROLE_VIEWER, 'Visualizador'),
    )

    work_space = models.ForeignKey(
        WorkSpace,
        on_delete=models.CASCADE,
        related_name='invites',
        verbose_name='Espaço de trabalho',
    )
    invited_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='workspace_invites',
        verbose_name='Usuário convidado',
    )
    invited_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_workspace_invites',
        verbose_name='Convidado por',
    )
    role = models.CharField(
        max_length=20,
        choices=INVITE_ROLE_CHOICES,
        default=WorkspaceMember.ROLE_EDITOR,
        verbose_name='Papel',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        verbose_name='Status',
    )

    class Meta:
        verbose_name = 'Convite de Espaço'
        verbose_name_plural = 'Convites de Espaços'
        ordering = ['-created_at']

    def __str__(self):
        return f"Convite para {self.invited_user.username} em {self.work_space.title} ({self.status})"
