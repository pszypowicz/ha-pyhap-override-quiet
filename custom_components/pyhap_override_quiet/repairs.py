"""Repair flow that removes the integration once HAP-python includes the fix."""
from __future__ import annotations

from typing import Any

from homeassistant.components.repairs import ConfirmRepairFlow, RepairsFlow
from homeassistant.core import HomeAssistant

from .const import DOMAIN


class RemoveIntegrationRepairFlow(ConfirmRepairFlow):
    """Confirm, then remove every config entry of this integration."""

    async def async_step_confirm(
        self, user_input: dict[str, str] | None = None
    ) -> Any:
        """Remove the config entries when the user confirms."""
        if user_input is not None:
            for entry in self.hass.config_entries.async_entries(DOMAIN):
                await self.hass.config_entries.async_remove(entry.entry_id)
        return await super().async_step_confirm(user_input)


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    data: dict[str, str | int | float | None] | None,
) -> RepairsFlow:
    """Create the fix flow for a repair issue of this integration."""
    return RemoveIntegrationRepairFlow()
