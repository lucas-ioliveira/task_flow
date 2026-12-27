import logging

from django.contrib.auth.models import User
from django.db import DatabaseError

from profiles.models import ContactDetails

logger = logging.getLogger(__name__)


class ProfileRepository:

    @staticmethod
    def get_user_by_id(user_id):
        return User.objects.filter(id=user_id).first()

    @staticmethod
    def email_exists_for_other_user(email, exclude_user_id):
        return User.objects.filter(email__iexact=email).exclude(id=exclude_user_id).exists()

    @staticmethod
    def get_contact_details(user):
        return ContactDetails.objects.filter(user=user).first()

    @staticmethod
    def update_address(user, phone, cep, address, number_address, district, city, state, complement):
        try:
            contact_details, _ = ContactDetails.objects.update_or_create(
                user=user,
                defaults={
                    'phone': phone,
                    'cep': cep,
                    'address': address,
                    'number_address': number_address,
                    'district': district,
                    'city': city,
                    'state': state,
                    'complement': complement,
                },
            )
            return contact_details
        except DatabaseError:
            logger.exception("Erro ao salvar detalhes de contato do usuário %s", user)
            return None

    @staticmethod
    def update_user(user_id, first_name, last_name, email):
        user = ProfileRepository.get_user_by_id(user_id)
        if not user:
            return None
        try:
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.save(update_fields=['first_name', 'last_name', 'email'])
            return user
        except DatabaseError:
            logger.exception("Erro ao atualizar usuário %s", user_id)
            return None
