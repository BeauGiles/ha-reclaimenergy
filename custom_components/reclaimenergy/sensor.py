"""Sensors for Heat Pump Power and Temperatures."""

import logging

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ReclaimV2Entity
from .reclaimv2 import ReclaimState

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    async_add_entities(
        [
            RunStatusSensor(coordinator=entry.runtime_data),
            WaterTempSensor(coordinator=entry.runtime_data),
            OutletTempSensor(coordinator=entry.runtime_data),
            InletTempSensor(coordinator=entry.runtime_data),
            DischargeTempSensor(coordinator=entry.runtime_data),
            SuctionTempSensor(coordinator=entry.runtime_data),
            EvaporatorTempSensor(coordinator=entry.runtime_data),
            AmbientTempSensor(coordinator=entry.runtime_data),
            CaseTempSensor(coordinator=entry.runtime_data),
            PowerSensor(coordinator=entry.runtime_data),
            CurrentSensor(coordinator=entry.runtime_data),
            CompressorHours(coordinator=entry.runtime_data),
            CompressorStarts(coordinator=entry.runtime_data),
            FanSpeed(coordinator=entry.runtime_data),
            CompressorSpeed(coordinator=entry.runtime_data),
            WaterPumpSpeed(coordinator=entry.runtime_data),
            ErrorCodeSensor(coordinator=entry.runtime_data),
            FaultFlags1Sensor(coordinator=entry.runtime_data),
            FaultFlags2Sensor(coordinator=entry.runtime_data),
            PVInputSensor(coordinator=entry.runtime_data),
            WifiSignalSensor(coordinator=entry.runtime_data),
            WifiChannelSensor(coordinator=entry.runtime_data),
        ]
    )


class ReclaimV2SensorBase(ReclaimV2Entity, SensorEntity):
    """Base class for reclaim sensors."""

    @callback
    def _handle_coordinator_update(self) -> None:
        if hasattr(self.coordinator.data, self._attr_translation_key):
            self._attr_native_value = getattr(
                self.coordinator.data, self._attr_translation_key
            )
            self.async_write_ha_state()


class ReclaimV2SensorTemp(ReclaimV2SensorBase):
    """Base class of temperature sensors."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT


class RunStatusSensor(ReclaimV2SensorBase):
    """Represents the reason the heat pump is currently running."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*ReclaimState.run_reasons.values(), "Off"]
    _attr_translation_key = "run_status"


class WaterTempSensor(ReclaimV2SensorTemp):
    """Represents the current water temperature at the bottom sensor."""

    _attr_translation_key = "water"


class OutletTempSensor(ReclaimV2SensorTemp):
    """Represents the current water temperature at the outlet."""

    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "outlet"


class InletTempSensor(ReclaimV2SensorTemp):
    """Represents the current water temperature at the inlet."""

    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "inlet"


class DischargeTempSensor(ReclaimV2SensorTemp):
    """Represents the discharge temperature."""

    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "discharge"


class SuctionTempSensor(ReclaimV2SensorTemp):
    """Represents the current suction temperature."""

    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "suction"


class EvaporatorTempSensor(ReclaimV2SensorTemp):
    """Represents the current evaporator temperature."""

    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "evaporator"


class AmbientTempSensor(ReclaimV2SensorTemp):
    """Represents the ambient temperature at the heat pump unit."""

    _attr_translation_key = "ambient"


class CaseTempSensor(ReclaimV2SensorTemp):
    """Represents the case temperature at the heat pump unit."""

    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "case"


class PowerSensor(ReclaimV2SensorBase):
    """Represents the current power usage of the heat pump."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "power"


class CurrentSensor(ReclaimV2SensorBase):
    """Represents the current power usage of the heat pump."""

    _attr_entity_registry_enabled_default = False
    _attr_device_class = SensorDeviceClass.CURRENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "current"


class CompressorHours(ReclaimV2SensorBase):
    """Represents the operating hours of the heat pump."""

    _attr_entity_registry_enabled_default = False
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_translation_key = "hours"


class CompressorStarts(ReclaimV2SensorBase):
    """Represents the number of cycles of the heat pump."""

    _attr_entity_registry_enabled_default = False
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_translation_key = "starts"


class WaterPumpSpeed(ReclaimV2SensorBase):
    """Represents water pump speed."""

    _attr_entity_registry_enabled_default = False
    _attr_native_unit_of_measurement = "rpm"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "waterspeed"


class CompressorSpeed(ReclaimV2SensorBase):
    """Represents compressor speed."""

    _attr_entity_registry_enabled_default = False
    _attr_native_unit_of_measurement = "rpm"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "compspeed"


class FanSpeed(ReclaimV2SensorBase):
    """Represents fan speed."""

    _attr_entity_registry_enabled_default = False
    _attr_native_unit_of_measurement = "rpm"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "fanspeed"


class ReclaimV2DiagnosticSensor(ReclaimV2SensorBase):
    """Base class for diagnostic sensors reporting raw controller values."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC


class ErrorCodeSensor(ReclaimV2DiagnosticSensor):
    """Represents the current error code, with the raw error history."""

    _attr_translation_key = "error_code"

    @callback
    def _handle_coordinator_update(self) -> None:
        data = self.coordinator.data
        history = [
            getattr(data, f"error_history_{i}", None) for i in range(1, 9)
        ]
        # write acknowledgements carry a single register, so keep the old history
        if None not in history:
            self._attr_extra_state_attributes = {"history": history}
        super()._handle_coordinator_update()


class FaultFlags1Sensor(ReclaimV2DiagnosticSensor):
    """Represents the first fault flag register."""

    _attr_translation_key = "fault_flags_1"


class FaultFlags2Sensor(ReclaimV2DiagnosticSensor):
    """Represents the second fault flag register."""

    _attr_translation_key = "fault_flags_2"


class PVInputSensor(ReclaimV2DiagnosticSensor):
    """Represents the PV input status."""

    _attr_translation_key = "pv_input"


class WifiSignalSensor(ReclaimV2DiagnosticSensor):
    """Represents the controller Wi-Fi signal strength."""

    _attr_entity_registry_enabled_default = False
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "wifi_signal"


class WifiChannelSensor(ReclaimV2DiagnosticSensor):
    """Represents the controller Wi-Fi channel."""

    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "wifi_channel"
