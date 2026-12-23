"""Binary sensor for Heat Pump State."""

import logging
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ReclaimV2Entity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary_sensor platform."""
    async_add_entities(
        [
            HeatPumpSensor(coordinator=entry.runtime_data),
            ProblemSensor(coordinator=entry.runtime_data),
        ]
    )


class HeatPumpSensor(ReclaimV2Entity, BinarySensorEntity):
    """Represents the current state of the heat pump."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_translation_key = "heatpump_state"
    _state_key = "pump"
    _attr_icon = "mdi:heat-pump"

    def _set_state(self, value: Any) -> None:
        self._attr_is_on = value


class ProblemSensor(ReclaimV2Entity, BinarySensorEntity):
    """On when the controller reports an error code or fault flag."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_translation_key = "problem"

    def _set_state(self, value: Any) -> None:
        self._attr_is_on = value
