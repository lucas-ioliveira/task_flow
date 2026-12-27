from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from authentication.views import (
    CustomLoginView,
    CustomLogoutView,
    CustomPasswordChangeView,
    CustomUserCreationView,
)

urlpatterns = [
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('register/', CustomUserCreationView.as_view(), name='register'),
    path('change-password/', CustomPasswordChangeView.as_view(), name='change_password'),
    path('change-password/success/', auth_views.PasswordChangeDoneView.as_view(), name='change_password_success'),
    # Password Reset Flow
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='authentication/password_reset_form.html',
            email_template_name='authentication/password_reset_email.txt',
            subject_template_name='authentication/password_reset_subject.txt',
            success_url=reverse_lazy('password_reset_done'),
        ),
        name='password_reset',
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='authentication/password_reset_done.html',
        ),
        name='password_reset_done',
    ),
    path(
        'password-reset-confirm/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='authentication/password_reset_confirm.html',
            success_url=reverse_lazy('password_reset_complete'),
        ),
        name='password_reset_confirm',
    ),
    path(
        'password-reset-complete/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='authentication/password_reset_complete.html',
        ),
        name='password_reset_complete',
    ),
]
