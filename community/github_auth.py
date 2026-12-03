"""Secure GitHub App authentication and API requests."""

import time
import logging
from pathlib import Path

import httpx
import jwt

from django.conf import settings
from django.core.cache import cache
from email.utils import parsedate_to_datetime


GITHUB_API_URL = "https://api.github.com"
GITHUB_API_VERSION = "2022-11-28"

logger = logging.getLogger(__name__)


class GitHubAuthError(Exception):
    """Raised when GitHub authentication or an API request fails."""


class GitHubRateLimitError(GitHubAuthError):
    """Raised when GitHub temporarily blocks requests due to rate limits."""

    def __init__(self, retry_after=60):
        self.retry_after = max(1, int(retry_after))
        super().__init__("GitHub API rate limit reached.")


def check_installation_rate_limit(installation_id):
    """
    Check whether a GitHub App installation is temporarily blocked.
    """

    if (
        isinstance(installation_id, bool)
        or not str(installation_id).isdecimal()
        or int(installation_id) <= 0
    ):
        raise GitHubAuthError("Invalid GitHub installation ID.")

    installation_id = int(installation_id)

    rate_limit_key = (
        f"github:installation:{installation_id}:rate_limit"
    )

    blocked_until = cache.get(rate_limit_key)

    if blocked_until is not None:

        retry_after = int(blocked_until - time.time())

        if retry_after > 0:
            raise GitHubRateLimitError(retry_after)

        cache.delete(rate_limit_key)


def record_installation_rate_limit(installation_id, response):
    """
    Record primary and secondary GitHub rate limits for an installation.
    """

    if installation_id is None:
        return

    remaining = response.headers.get("X-RateLimit-Remaining")
    reset_at = response.headers.get("X-RateLimit-Reset")
    retry_header = response.headers.get("Retry-After")

    # Inspect GitHub's response message for secondary rate limits.
    response_body = response.text.lower()

    secondary_rate_limit = (
        "secondary rate limit" in response_body
        or "rate limit exceeded" in response_body
        or "abuse detection" in response_body
    )

    rate_limited = (
        response.status_code == 429
        or (
            response.status_code == 403
            and (
                remaining == "0"
                or retry_header is not None
                or secondary_rate_limit
            )
        )
    )

    retry_after = None

    if rate_limited:

        # Use at least 60 seconds when GitHub gives no retry time.
        retry_after = 60

        if retry_header:

            try:
                retry_after = max(1, int(retry_header))

            except ValueError:
                try:
                    retry_time = parsedate_to_datetime(
                        retry_header
                    ).timestamp()

                    retry_after = max(
                        1,
                        int(retry_time - time.time()),
                    )

                except (TypeError, ValueError, OverflowError):
                    pass

        elif remaining == "0" and reset_at:

            try:
                retry_after = max(
                    1,
                    int(reset_at) - int(time.time()),
                )
            except ValueError:
                pass

    elif remaining == "0" and reset_at:

        try:
            retry_after = max(
                1,
                int(reset_at) - int(time.time()),
            )
        except ValueError:
            pass

    if retry_after is not None:

        rate_limit_key = (
            f"github:installation:{int(installation_id)}:rate_limit"
        )

        cache.set(
            rate_limit_key,
            time.time() + retry_after,
            timeout=retry_after,
        )

    if rate_limited:
        raise GitHubRateLimitError(retry_after)

def generate_github_app_jwt():
    """
    Generate a signed JWT to authenticate ColabVerse's GitHub App.

    This token identifies the GitHub App, not an individual user.
    """

    app_id = getattr(settings, "GITHUB_APP_ID", None)

    private_key_text = getattr(settings, "GITHUB_APP_PRIVATE_KEY", "")
    private_key_path = getattr(settings, "GITHUB_APP_PRIVATE_KEY_PATH", None)

    if not app_id or not (private_key_text or private_key_path):
        raise GitHubAuthError("GitHub App credentials are not configured.")

    if private_key_text:
        private_key = private_key_text.replace("\\n", "\n").encode("utf-8")
    else:
        try:
            private_key = Path(private_key_path).expanduser().read_bytes()
        except OSError as exc:
            raise GitHubAuthError(
                "Unable to read the GitHub App private key."
            ) from exc

    now = int(time.time())

    payload = {
        "iat": now - 60,
        "exp": now + 540,
        "iss": str(app_id),
    }

    try:
        return jwt.encode(
            payload,
            private_key,
            algorithm="RS256",
        )

    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise GitHubAuthError(
            "Unable to generate the GitHub App JWT."
        ) from exc


def github_api_request(
    method,
    endpoint,
    *,
    token,
    json_data=None,
    group_id=None,
    installation_id=None,
):
    """
    Send an authenticated request to the GitHub REST API.

    Monitor rate limits and temporarily block requests when an
    installation exhausts its GitHub API allowance.
    """

    # Only allow GitHub API paths, not arbitrary external URLs.
    if not endpoint.startswith("/") or endpoint.startswith("//"):
        raise GitHubAuthError("Invalid GitHub API endpoint.")

    if "\\" in endpoint or "://" in endpoint:
        raise GitHubAuthError("Invalid GitHub API endpoint.")

    if method.upper() not in {"GET", "POST"}:
        raise GitHubAuthError("Unsupported GitHub API method.")

    if not token:
        raise GitHubAuthError("GitHub authentication token is missing.")

    # Check the shared installation-level rate limit.
    if installation_id is not None:
        check_installation_rate_limit(installation_id)
        installation_id = int(installation_id)

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
        "User-Agent": "ColabVerse",
    }

    try:
        with httpx.Client(
            base_url=GITHUB_API_URL,
            timeout=10.0,
            follow_redirects=False,
            trust_env=False,
        ) as client:

            response = client.request(
                method.upper(),
                endpoint,
                headers=headers,
                json=json_data,
            )

            logger.info(
                "GitHub App API rate limit | "
                "group_id=%s | installation_id=%s | "
                "limit=%s | remaining=%s | used=%s | "
                "reset=%s | resource=%s",
                group_id,
                installation_id,
                response.headers.get("X-RateLimit-Limit"),
                response.headers.get("X-RateLimit-Remaining"),
                response.headers.get("X-RateLimit-Used"),
                response.headers.get("X-RateLimit-Reset"),
                response.headers.get("X-RateLimit-Resource"),
            )

            # Record rate-limit information using the shared helper.
            record_installation_rate_limit(
                installation_id,
                response,
            )

            response.raise_for_status()

            return response.json()

    except GitHubRateLimitError:
        raise

    except httpx.HTTPStatusError as exc:

        status_code = exc.response.status_code

        raise GitHubAuthError(
            f"GitHub API returned HTTP {status_code}."
        ) from None

    except httpx.RequestError as exc:

        error_type = type(exc).__name__

        raise GitHubAuthError(
            f"GitHub API connection failed: {error_type}."
        ) from None

    except ValueError:

        raise GitHubAuthError(
            "GitHub API returned an invalid JSON response."
        ) from None


def get_installation_access_token(installation_id, group_id=None):
    """
    Request a temporary token for a GitHub App installation.

    The installation must be independently verified and authorized
    before this function is called.
    """

    if (
        isinstance(installation_id, bool)
        or not str(installation_id).isdecimal()
        or int(installation_id) <= 0
    ):
        raise GitHubAuthError("Invalid GitHub installation ID.")

    installation_id = int(installation_id)

    app_jwt = generate_github_app_jwt()

    # This request authenticates as the GitHub App itself.
    # Installation-level rate-limit checks apply to requests
    # made with the installation access token, not this request.
    result = github_api_request(
        "POST",
        f"/app/installations/{installation_id}/access_tokens",
        token=app_jwt,
        group_id=group_id,
    )

    access_token = result.get("token")

    if not access_token:
        raise GitHubAuthError(
            "GitHub did not return a GitHub App installation access token."
        )

    return access_token