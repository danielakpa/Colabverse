"""Google social authentication rules for ColabVerse."""

import logging

from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib.auth import get_user_model


logger = logging.getLogger(__name__)

User = get_user_model()


class CodeViewSocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Control Google authentication and registration for ColabVerse.
    """

    def is_open_for_signup(self, request, sociallogin):
        """
        Allow new registrations through Google only.
        """

        if sociallogin.account.provider != "google":
            return False

        return super().is_open_for_signup(request, sociallogin)

    def populate_user(self, request, sociallogin, data):
        """
        Populate a new ColabVerse user with Google's account details.
        """

        user = super().populate_user(request, sociallogin, data)

        if user.email:
            user.email = user.email.strip().lower()

        google_data = sociallogin.account.extra_data or {}

        first_name = google_data.get("given_name", "")
        last_name = google_data.get("family_name", "")

        if first_name:
            user.first_name = str(first_name).strip()[:150]

        if last_name:
            user.last_name = str(last_name).strip()[:150]

        user.username = ""

        return user

    def on_authentication_error(
        self,
        request,
        provider,
        error=None,
        exception=None,
        extra_context=None,
    ):
        """
        Log safe diagnostic details when social authentication fails.
        """

        logger.error(
            "Social authentication failed: provider=%s, "
            "error_type=%s, exception_type=%s",
            getattr(provider, "id", "unknown"),
            type(error).__name__ if error is not None else "None",
            type(exception).__name__ if exception is not None else "None",
        )

        return super().on_authentication_error(
            request,
            provider,
            error=error,
            exception=exception,
            extra_context=extra_context,
        )