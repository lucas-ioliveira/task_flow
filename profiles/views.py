from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View

from profiles.repository import ProfileRepository
from profiles.service import ProfileService
from workspace.repository import WorkSpaceRepository


@method_decorator(login_required, name='dispatch')
class ProfileView(View):
    template_name = 'profiles/profiles.html'

    def get(self, request):
        contact_details = ProfileRepository.get_contact_details(request.user)
        work_space = WorkSpaceRepository.get_all_work_space(request.user)

        context = {
            'work_space': work_space,
            'contact_details': contact_details,
        }
        return render(request, self.template_name, context)


@method_decorator(login_required, name='dispatch')
class AddressView(View):
    def get(self, request):
        address = ProfileService.get_address(request)
        return JsonResponse({'address': address}, status=200)


@method_decorator(login_required, name='dispatch')
class AddressUpdateView(View):
    def post(self, request):
        data = {
            'cep': request.POST.get('cep'),
            'address': request.POST.get('logradouro'),
            'number_address': request.POST.get('numero'),
            'district': request.POST.get('bairro'),
            'city': request.POST.get('cidade'),
            'state': request.POST.get('uf'),
            'complement': request.POST.get('complemento'),
            'phone': request.POST.get('telefone'),
            'user': request.user,
        }

        address = ProfileService.update_address(data)
        if not address:
            messages.error(request, 'Ocorreu um erro ao atualizar o endereço!')
            return redirect('profile')
        messages.success(request, 'Endereço atualizado com sucesso!')
        return redirect('profile')


@method_decorator(login_required, name='dispatch')
class UserUpdateView(View):
    def post(self, request, pk):
        if request.user.id != pk:
            return HttpResponseForbidden('Você não tem permissão para alterar outro usuário.')

        data = {
            'user_id': request.user.id,
            'first_name': request.POST.get('first_name'),
            'last_name': request.POST.get('last_name'),
            'email': request.POST.get('email'),
        }

        user_updated = ProfileService.update_user(data)
        if not user_updated:
            messages.error(request, 'Ocorreu um erro ao atualizar o usuário.')
            return redirect('profile')

        messages.success(request, 'Usuário atualizado com sucesso.')
        return redirect('profile')
