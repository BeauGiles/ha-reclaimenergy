"""Timer settings for Heat Pump."""

from datetime import time
import logging
from typing import Any

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ReclaimV2Entity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the time platform."""
    async_add_entities(
        [
            Mode5Timer1Start(coordinator=entry.runtime_data),
            Mode5Timer2Start(coordinator=entry.runtime_data),
            Mode6Timer1Start(coordinator=entry.runtime_data),
            Mode6Timer2Start(coordinator=entry.runtime_data),
            Mode7Start(coordinator=entry.runtime_data),
            Mode8Start(coordinator=entry.runtime_data),
        ]
    )


class ReclaimV2TimerBase(ReclaimV2Entity, TimeEntity):
    """Represents the timer parameters of the heat pump."""

    _attr_entity_registry_enabled_default = False

    def _set_state(self, value: Any) -> None:
        valid = value is not None and value < 24
        self._attr_native_value = time(hour=value) if valid else None

    async def async_set_value(self, value: time) -> None:
        """Set timer start."""
        if value.minute != 0 or value.second != 0:
            raise ServiceValidationError("Only whole hours are permitted")
        await self.coordinator.async_set_value(self._attr_translation_key, value.hour)


class Mode5Timer1Start(ReclaimV2TimerBase):
    """Represents the timer parameters of the heat pump."""

    _attr_translation_key = "mode5_timer1_start"


class Mode5Timer2Start(ReclaimV2TimerBase):
    """Represents the timer parameters of the heat pump."""

    _attr_translation_key = "mode5_timer2_start"


class Mode6Timer1Start(ReclaimV2TimerBase):
    """Represents the timer parameters of the heat pump."""

    _attr_translation_key = "mode6_timer1_start"


class Mode6Timer2Start(ReclaimV2TimerBase):
    """Represents the timer parameters of the heat pump."""

    _attr_translation_key = "mode6_timer2_start"


class Mode7Start(ReclaimV2TimerBase):
    """Represents the timer parameters of the heat pump."""

    _attr_translation_key = "mode7_start"


class Mode8Start(ReclaimV2TimerBase):
    """Represents the timer parameters of the heat pump."""

    _attr_translation_key = "mode8_start"
