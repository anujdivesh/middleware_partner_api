"""DRF token auth where tokens expire after settings.API_TOKEN_LIFETIME (None = never)."""

from django.conf import settings
from django.utils import timezone
from rest_framework import exceptions
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token


def token_expires_at(token: Token):
    if settings.API_TOKEN_LIFETIME is None:
        return None
    return token.created + settings.API_TOKEN_LIFETIME


def token_is_expired(token: Token) -> bool:
    expires_at = token_expires_at(token)
    return expires_at is not None and timezone.now() >= expires_at


class ExpiringTokenAuthentication(TokenAuthentication):
    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token_is_expired(token):
            token.delete()
            raise exceptions.AuthenticationFailed(
                "Token has expired. Request a new one from /partner_api/api-token-auth/."
            )
        return user, token
