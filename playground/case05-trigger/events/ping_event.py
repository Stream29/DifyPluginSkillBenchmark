"""Ping Event Handler Implementation."""

from collections.abc import Mapping
from typing import Any

from werkzeug import Request
from dify_plugin.entities.trigger import Variables
from dify_plugin.interfaces.trigger import Event


class PingEvent(Event):
    """Handler for ping events."""

    def _on_event(
        self,
        request: Request,
        parameters: Mapping[str, Any],
        payload: Mapping[str, Any],
    ) -> Variables:
        """Process ping event and return workflow variables."""
        return Variables(variables=dict(payload))
