"""Ping Trigger Provider Implementation."""

from collections.abc import Mapping
from typing import Any

import httpx
from werkzeug import Request, Response
from dify_plugin.entities.provider_config import CredentialType
from dify_plugin.entities.trigger import (
    EventDispatch,
    Subscription,
    UnsubscribeResult,
)
from dify_plugin.errors.trigger import (
    SubscriptionError,
    TriggerDispatchError,
    TriggerProviderCredentialValidationError,
)
from dify_plugin.interfaces.trigger import Trigger, TriggerSubscriptionConstructor


class PingTrigger(Trigger):
    """Trigger handler that dispatches incoming events."""

    def _dispatch_event(
        self, subscription: Subscription, request: Request
    ) -> EventDispatch:
        """Dispatch incoming webhook to appropriate events."""
        try:
            payload = request.get_json(force=True)
        except Exception as e:
            raise TriggerDispatchError(f"Invalid JSON payload: {e}")

        event_type = payload.get("event", "ping")
        user_id = str(payload.get("user_id", "unknown"))

        response = Response(
            response='{"status": "dispatched"}',
            status=200,
            mimetype="application/json",
        )

        return EventDispatch(
            user_id=user_id,
            events=[event_type],
            response=response,
        )


class PingSubscriptionConstructor(TriggerSubscriptionConstructor):
    """Subscription constructor for ping trigger."""

    def _validate_api_key(self, credentials: Mapping[str, Any]) -> None:
        """Validate API credentials."""
        token = credentials.get("token")
        if not token:
            raise TriggerProviderCredentialValidationError("Token required")

    def _create_subscription(
        self,
        endpoint: str,
        parameters: Mapping[str, Any],
        credentials: Mapping[str, Any],
        credential_type: CredentialType,
    ) -> Subscription:
        """Create subscription and POST to mock server."""
        token = credentials.get("token", "")
        base_url = credentials.get("base_url", "http://127.0.0.1:5105")
        event = parameters.get("event", "ping")

        # POST to mock server to register subscription
        try:
            response = httpx.post(
                f"{base_url}/trigger/subscribe",
                json={
                    "token": token,
                    "event": event,
                    "endpoint": endpoint,
                },
                timeout=10,
            )
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise SubscriptionError(f"Failed to subscribe: {e}")

        return Subscription(
            endpoint=endpoint,
            parameters=dict(parameters),
            properties={
                "event": event,
                "token": token,
            },
        )

    def _delete_subscription(
        self,
        subscription: Subscription,
        credentials: Mapping[str, Any],
        credential_type: CredentialType,
    ) -> UnsubscribeResult:
        """Delete subscription."""
        return UnsubscribeResult(success=True, message="Subscription deleted")

    def _refresh_subscription(
        self,
        subscription: Subscription,
        credentials: Mapping[str, Any],
        credential_type: CredentialType,
    ) -> Subscription:
        """Refresh subscription."""
        import time

        WEBHOOK_TTL = 30 * 24 * 60 * 60  # 30 days
        return Subscription(
            expires_at=int(time.time()) + WEBHOOK_TTL,
            endpoint=subscription.endpoint,
            parameters=subscription.parameters,
            properties=subscription.properties,
        )

    def _fetch_parameter_options(
        self,
        parameter: str,
        credentials: Mapping[str, Any],
        credential_type: CredentialType,
    ) -> list:
        """Fetch dynamic options for parameters."""
        return []

    def _invoke_trigger_event(
        self,
        event: str,
        payload: Mapping[str, Any],
        credentials: Mapping[str, Any],
    ) -> dict:
        """Invoke trigger event by POSTing to mock server."""
        token = credentials.get("token", "")
        base_url = credentials.get("base_url", "http://127.0.0.1:5105")

        try:
            response = httpx.post(
                f"{base_url}/trigger/event",
                json={
                    "token": token,
                    "event": event,
                    "payload": dict(payload),
                },
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise SubscriptionError(f"Failed to invoke event: {e}")
