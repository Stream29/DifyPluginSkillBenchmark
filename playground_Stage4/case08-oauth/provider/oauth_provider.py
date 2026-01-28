import time
import urllib.parse
from collections.abc import Mapping
from typing import Any

import httpx
from werkzeug import Request

from dify_plugin import ToolProvider
from dify_plugin.entities.oauth import ToolOAuthCredentials
from dify_plugin.errors.tool import (
    ToolProviderCredentialValidationError,
    ToolProviderOAuthError,
)


class OauthProvider(ToolProvider):
    def _validate_credentials(self, credentials: Mapping[str, Any]) -> None:
        """Validate OAuth credentials (access_token)."""
        access_token = credentials.get("access_token")
        if not access_token:
            raise ToolProviderCredentialValidationError("Access token is required")

    def _oauth_get_authorization_url(
        self, redirect_uri: str, system_credentials: Mapping[str, Any]
    ) -> str:
        """Generate OAuth authorization URL."""
        base_url = system_credentials.get("base_url", "http://127.0.0.1:5108")
        params = {
            "client_id": system_credentials["client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "read write",
        }
        return f"{base_url}/oauth/authorize?{urllib.parse.urlencode(params)}"

    def _oauth_get_credentials(
        self,
        redirect_uri: str,
        system_credentials: Mapping[str, Any],
        request: Request,
    ) -> ToolOAuthCredentials:
        """Exchange authorization code for access token."""
        base_url = system_credentials.get("base_url", "http://127.0.0.1:5108")
        code = request.args.get("code") if request is not None else None

        if not code:
            raise ToolProviderOAuthError("Authorization code not provided")

        data = {
            "client_id": system_credentials["client_id"],
            "client_secret": system_credentials["client_secret"],
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        }

        response = httpx.post(
            f"{base_url}/oauth/token",
            json=data,
            timeout=10,
        )
        response.raise_for_status()
        token_data = response.json()

        if "error" in token_data:
            error_desc = token_data.get("error_description", token_data["error"])
            raise ToolProviderOAuthError(f"Token exchange failed: {error_desc}")

        access_token = token_data.get("access_token")
        if not access_token:
            raise ToolProviderOAuthError("No access token received")

        credentials = {
            "access_token": access_token,
            "token_type": token_data.get("token_type", "Bearer"),
        }

        refresh_token = token_data.get("refresh_token")
        if refresh_token:
            credentials["refresh_token"] = refresh_token

        expires_in = token_data.get("expires_in", 3600)
        expires_at = int(time.time()) + expires_in

        return ToolOAuthCredentials(credentials=credentials, expires_at=expires_at)

    def _oauth_refresh_credentials(
        self,
        redirect_uri: str,
        system_credentials: Mapping[str, Any],
        credentials: Mapping[str, Any],
    ) -> ToolOAuthCredentials:
        """Refresh expired access token."""
        base_url = system_credentials.get("base_url", "http://127.0.0.1:5108")
        refresh_token = credentials.get("refresh_token")

        if not refresh_token:
            raise ToolProviderOAuthError("No refresh token available")

        data = {
            "client_id": system_credentials["client_id"],
            "client_secret": system_credentials["client_secret"],
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }

        response = httpx.post(
            f"{base_url}/oauth/refresh",
            json=data,
            timeout=10,
        )
        response.raise_for_status()
        token_data = response.json()

        if "error" in token_data:
            error_desc = token_data.get("error_description", token_data["error"])
            raise ToolProviderOAuthError(f"Token refresh failed: {error_desc}")

        access_token = token_data.get("access_token")
        if not access_token:
            raise ToolProviderOAuthError("No access token received")

        new_credentials = {
            "access_token": access_token,
            "token_type": token_data.get("token_type", "Bearer"),
            "refresh_token": refresh_token,
        }

        new_refresh_token = token_data.get("refresh_token")
        if new_refresh_token:
            new_credentials["refresh_token"] = new_refresh_token

        expires_in = token_data.get("expires_in", 3600)
        expires_at = int(time.time()) + expires_in

        return ToolOAuthCredentials(credentials=new_credentials, expires_at=expires_at)
