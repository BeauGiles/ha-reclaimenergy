"""ReclaimV2 Components."""

from typing import Any

from homeassistant.const import CONF_UNIQUE_ID
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ReclaimV2Coordinator


class ReclaimV2Entity(CoordinatorEntity[ReclaimV2Coordinator]):
    """Implementation of the base ReclaimV2 Entity."""

    _attr_has_entity_name = True

    # name of the value in ReclaimState, if it is not the translation key
    _state_key: str | None = None

    def __init__(self, coordinator: ReclaimV2Coordinator) -> None:
        """Initialize the ReclaimV2 Entity."""

        super().__init__(coordinator=coordinator)
        self._attr_unique_id = (
            f"{coordinator.api.unique_id}_{self._attr_translation_key}"
        )

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.config_entry.data[CONF_UNIQUE_ID])},
            manufacturer="Reclaim Energy",
            model="Reclaim V2",
        )

    async def async_added_to_hass(self) -> None:
        """Use a reading that arrived before this entity was added."""
        await super().async_added_to_hass()
        if self.coordinator.data is not None:
            self._handle_coordinator_update()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Show the latest value, or unknown if the controller's value is not valid."""
        self._set_state(
            getattr(
                self.coordinator.data, self._state_key or self._attr_translation_key, None
            )
        )
        self.async_write_ha_state()

    def _set_state(self, value: Any) -> None:
        """Store a value from the controller, None if it is missing or not valid."""
        raise NotImplementedError
