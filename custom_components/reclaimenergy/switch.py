"""Switch for Heat Pump Boost mode."""

import logging
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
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
    async_add_entities([BoostSwitch(coordinator=entry.runtime_data)])


class BoostSwitch(ReclaimV2Entity, SwitchEntity):
    """Represents the boost state of the heat pump."""

    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_translation_key = "boost_switch"
    _state_key = "boost"
    _attr_icon = "mdi:rocket"

    def _set_state(self, value: Any) -> None:
        self._attr_is_on = value

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on Boost Mode."""
        await self.coordinator.async_set_value("boost", True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off Boost Mode."""
        await self.coordinator.async_set_value("boost", False)
