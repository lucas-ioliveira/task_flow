import logging

from django.contrib.auth.models import User
from django.db import IntegrityError

logger = logging.getLogger(__name__)


class AuthenticationRepository:

    @staticmethod
    def get_user_by_username(username):
        return User.objects.filter(username=username).first()

    @staticmethod
    def get_user_by_email(email):
        return User.objects.filter(email__iexact=email).first()

    @staticmethod
    def create_user(first_name, last_name, email, username, password):
        try:
            return User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
        except IntegrityError:
            logger.exception("Erro de integridade ao criar usuário '%s'", username)
            return None
