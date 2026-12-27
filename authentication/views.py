from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View

from authentication.service import AuthenticationService


class CustomLoginView(LoginView):
    template_name = 'authentication/login.html'
    success_url = reverse_lazy('dashboard')

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.success_url)
        return render(request, self.template_name)

    def post(self, request, *args, **kwargs):
        response = AuthenticationService.login_user(request)
        if response["error"]:
            messages.error(request, response["message"])
            return redirect('login')

        messages.success(request, response["message"])
        return redirect(self.success_url)


class CustomLogoutView(LogoutView):
    http_method_names = ['post', 'options']


class CustomUserCreationView(View):
    template_name = 'authentication/register.html'
    success_url = reverse_lazy('login')

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return render(request, self.template_name)

    def post(self, request):
        response = AuthenticationService.create_user(request)
        if response["error"]:
            messages.error(request, response["message"])
            return redirect('register')

        messages.success(request, response["message"])
        return redirect(self.success_url)


@method_decorator(login_required, name='dispatch')
class CustomPasswordChangeView(PasswordChangeView):
    template_name = 'profiles/profiles.html'
    success_url = reverse_lazy('profile')

    def form_valid(self, form):
        messages.success(self.request, "Sua senha foi alterada com sucesso!")
        return super().form_valid(form)

    def form_invalid(self, form):
        for errors in form.errors.values():
            for error in errors:
                messages.error(self.request, error)
        return redirect('profile')
