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
        """Allow new registrations through Google only."""

        if sociallogin.account.provider != "google":
            return False

        return super().is_open_for_signup(request, sociallogin)

    def populate_user(self, request, sociallogin, data):
        """Populate a new user with Google's account details."""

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

    def list_apps(self, request, provider=None, client_id=None):
        """Log which Google OAuth applications are available."""

        apps = super().list_apps(
            request,
            provider=provider,
            client_id=client_id,
        )

        for app in apps:
            secret = app.secret or ""

            logger.warning(
                "OAuth application diagnostic: "
                "provider=%s, app_id=%s, client_id=%s, "
                "source=%s, secret_present=%s, "
                "secret_length=%s, secret_has_outer_whitespace=%s",
                app.provider,
                app.pk,
                app.client_id,
                "database" if app.pk else "settings",
                bool(secret),
                len(secret),
                secret != secret.strip(),
            )

        return apps

    def on_authentication_error(
        self,
        request,
        provider,
        error=None,
        exception=None,
        extra_context=None,
    ):
        """Log the OAuth error without exposing credentials."""

        error_message = "No additional error information"

        if exception and exception.args:
            error_message = str(exception.args[0])[:500]

        logger.error(
            "Social authentication failed: "
            "provider=%s, error_type=%s, "
            "exception_type=%s, details=%s",
            getattr(provider, "id", "unknown"),
            type(error).__name__ if error is not None else "None",
            type(exception).__name__ if exception is not None else "None",
            error_message,
        )

        return super().on_authentication_error(
            request,
            provider,
            error=error,
            exception=exception,
            extra_context=extra_context,
        )