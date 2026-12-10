"""Monkey-patch pyhap.characteristic.Characteristic.override_properties.

HAP-python before 5.1.0 calls valid_value_or_raise inside override_properties'
recovery path, which logs at ERROR before raising. The exception is caught and
recovery is the intended behavior, but the ERROR line still surfaces in HA's
log every time a HomeKit accessory restricts valid_values such that the format
default falls outside (e.g. alarm panels without ARM_HOME, where
SecuritySystem*State defaults to StayArmed=0 but valid_values excludes 0).

On those versions, replace override_properties with an equivalent that performs
the membership check directly. HAP-python 5.1.0 ships the same fix
(ikalchev/HAP-python#491), and Home Assistant 2026.12.0 is the first release
that bundles it. On HAP-python 5.1.0 and later the patch is not applied.

Either way, the integration raises a repair issue that tells the user how to
retire it: update Home Assistant first if needed, then remove the integration.
"""
from __future__ import annotations

import logging

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.typing import ConfigType
from pyhap.characteristic import (
    PROP_VALID_VALUES,
    Characteristic,
    _validate_properties,
)
from pyhap.const import MAJOR_VERSION, MINOR_VERSION
from pyhap.const import __version__ as PYHAP_VERSION

from .const import (
    DOMAIN,
    FIXED_HA_VERSION,
    FIXED_PYHAP_VERSION,
    ISSUE_NOT_NEEDED,
    ISSUE_UPDATE_HOME_ASSISTANT,
    LEARN_MORE_URL,
)

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)

PYHAP_HAS_FIX = (MAJOR_VERSION, MINOR_VERSION) >= tuple(
    int(part) for part in FIXED_PYHAP_VERSION.split(".")[:2]
)


def _override_properties_quiet(
    self: Characteristic,
    properties: dict | None = None,
    valid_values: dict | None = None,
) -> None:
    if not properties and not valid_values:
        raise ValueError("No properties or valid_values specified to override.")

    self._clear_cache()

    if properties:
        _validate_properties(properties)
        self._properties.update(properties)

    if valid_values:
        self._properties[PROP_VALID_VALUES] = valid_values

    if self._always_null:
        self.value = None
        return

    try:
        candidate = self.to_valid_value(self._value)
    except ValueError:
        self.value = self._get_default_value()
        return

    valid_values_dict = self._properties.get(PROP_VALID_VALUES)
    if valid_values_dict and candidate not in valid_values_dict.values():
        self.value = self._get_default_value()
    else:
        self.value = candidate


if not PYHAP_HAS_FIX:
    _ORIGINAL_OVERRIDE_PROPERTIES = Characteristic.override_properties
    Characteristic.override_properties = _override_properties_quiet
    _LOGGER.debug(
        "Patched pyhap.characteristic.Characteristic.override_properties "
        "(was %s)",
        _ORIGINAL_OVERRIDE_PROPERTIES.__qualname__,
    )


@callback
def _async_create_retire_issue(hass: HomeAssistant) -> None:
    """Raise the repair issue that tells the user how to retire this integration."""
    placeholders = {
        "pyhap_version": PYHAP_VERSION,
        "fixed_pyhap_version": FIXED_PYHAP_VERSION,
        "fixed_ha_version": FIXED_HA_VERSION,
    }
    if PYHAP_HAS_FIX:
        ir.async_create_issue(
            hass,
            DOMAIN,
            ISSUE_NOT_NEEDED,
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_NOT_NEEDED,
            translation_placeholders=placeholders,
            learn_more_url=LEARN_MORE_URL,
        )
    else:
        ir.async_create_issue(
            hass,
            DOMAIN,
            ISSUE_UPDATE_HOME_ASSISTANT,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_UPDATE_HOME_ASSISTANT,
            translation_placeholders=placeholders,
            learn_more_url=LEARN_MORE_URL,
        )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Raise the retire issue and migrate a legacy configuration.yaml entry."""
    _async_create_retire_issue(hass)
    if DOMAIN in config and not PYHAP_HAS_FIX:
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": SOURCE_IMPORT},
                data={},
            )
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Log at INFO level whether the import-time patch is active."""
    if PYHAP_HAS_FIX:
        _LOGGER.info(
            "HAP-python %s includes the override_properties fix, patch not "
            "applied. This integration can be removed",
            PYHAP_VERSION,
        )
    else:
        _LOGGER.info(
            "pyhap.characteristic.Characteristic.override_properties patch active"
        )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the config entry. The monkey-patch remains active until HA restart."""
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clear the retire issue once the user removes the integration."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_NOT_NEEDED)
    ir.async_delete_issue(hass, DOMAIN, ISSUE_UPDATE_HOME_ASSISTANT)
