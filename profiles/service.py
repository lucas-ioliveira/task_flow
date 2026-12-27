import logging
import re

import requests
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from profiles.repository import ProfileRepository

logger = logging.getLogger(__name__)


class ProfileService:

    @staticmethod
    def get_address(request):
        raw_cep = request.GET.get("cep") or ""
        cep = re.sub(r'\D', '', raw_cep)
        if len(cep) != 8:
            return None

        url = f'https://cep.awesomeapi.com.br/json/{cep}'
        try:
            response = requests.get(url, timeout=5)
            if response.status_code != 200:
                return None
            data = response.json()
            return {
                'address': data.get('address', ''),
                'district': data.get('district', ''),
                'city': data.get('city', ''),
                'uf': data.get('state', ''),
            }
        except (requests.RequestException, ValueError):
            logger.warning("Falha ao consultar CEP %s na AwesomeAPI", cep, exc_info=True)
            return None

    @staticmethod
    def update_address(data):
        user = data.get('user')
        if not user:
            return None

        phone = re.sub(r'\D', '', data.get('phone') or '')
        cep = re.sub(r'\D', '', data.get('cep') or '')
        if len(cep) != 8:
            return None

        address = (data.get('address') or '').strip()
        number_address = (data.get('number_address') or '').strip()
        district = (data.get('district') or '').strip()
        city = (data.get('city') or '').strip()
        state = (data.get('state') or '').strip().upper()[:2]
        complement = (data.get('complement') or '').strip()

        return ProfileRepository.update_address(
            user, phone, cep, address, number_address, district, city, state, complement
        )

    @staticmethod
    def update_user(data):
        user_id = data.get('user_id')
        first_name = (data.get('first_name') or '').strip()
        last_name = (data.get('last_name') or '').strip()
        email = (data.get('email') or '').strip().lower()

        if not all([user_id, first_name, last_name, email]):
            return None

        try:
            validate_email(email)
        except ValidationError:
            return None

        if ProfileRepository.email_exists_for_other_user(email, exclude_user_id=user_id):
            return None

        return ProfileRepository.update_user(user_id, first_name, last_name, email)
