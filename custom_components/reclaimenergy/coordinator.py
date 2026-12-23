"""ReclaimV2 DataUpdateCoordinator."""

import contextlib
from datetime import timedelta
import logging
from typing import Any

from homeassistant.const import CONF_UNIQUE_ID
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import CONF_CACERT_PATH, CONF_CERT_PATH, CONF_KEY_PATH, DOMAIN
from .reclaimv2 import MessageListener, ReclaimError, ReclaimState, ReclaimV2

_LOGGER = logging.getLogger(__name__)

STARTUP_INTERVAL = 10
FAST_INTERVAL = 30
SLOW_INTERVAL = 300

# readings are too old to trust after three missed slow polls
STALE_AFTER = 900

# stop asking so often if the controller has not replied after 5 minutes
STARTUP_REQUESTS = 30


class ReclaimMessageListener(MessageListener):
    """Process incoming messages."""

    def __init__(self, coordinator) -> None:
        """Initialise listener."""
        self.coordinator = coordinator

    def on_message(self, state: ReclaimState) -> None:
        """Handle incoming messages."""
        with contextlib.suppress(AttributeError):
            # acknowledgements lack these values, so only a full reading gets past here
            running = state.pump or state.power
            self.coordinator.set_update_interval(
                FAST_INTERVAL if running else SLOW_INTERVAL
            )
        self.coordinator.async_message_received(state)


class ReclaimV2Coordinator(DataUpdateCoordinator[ReclaimState]):
    """Class to fetch data from ReclaimV2 Heat Pump Controller."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize coordinator."""

        super().__init__(
            hass=hass,
            logger=_LOGGER,
            name=DOMAIN,
            always_update=False,
        )

        self.api = ReclaimV2(
            int(self.config_entry.data[CONF_UNIQUE_ID]),
            self.config_entry.data[CONF_CACERT_PATH],
            self.config_entry.data[CONF_CERT_PATH],
            self.config_entry.data[CONF_KEY_PATH],
        )

        self._poll_seconds = None
        self._cancel_updates = None
        self._cancel_stale = None
        self._startup_requests = 0

    async def async_start(self) -> None:
        """Connect and start polling, raising OSError if the certificates are bad."""
        await self.api.load_certificates()
        self.api.connect(ReclaimMessageListener(self))
        self._restart_stale_timer()

        # the first reply can be missed, so ask often until a reading arrives
        self.set_update_interval(STARTUP_INTERVAL)

    @callback
    def async_message_received(self, state: ReclaimState) -> None:
        """Merge a message into the last reading, as some carry a single register."""
        self._restart_stale_timer()
        previous = self.data.data if self.data else {}
        self.async_set_updated_data(ReclaimState({**previous, **state.data}))

    def _restart_stale_timer(self) -> None:
        if self._cancel_stale:
            self._cancel_stale()
        self._cancel_stale = async_call_later(
            self.hass, STALE_AFTER, self._async_mark_stale
        )

    @callback
    def _async_mark_stale(self, _) -> None:
        """Make the entities unavailable until the controller is heard from again."""
        self._cancel_stale = None
        self.async_set_update_error(
            TimeoutError(f"nothing received for {STALE_AFTER // 60} minutes")
        )

    async def async_set_value(self, name: str, value: Any) -> None:
        """Send a new value to the controller."""
        try:
            await self.api.set_value(name, value)
        except ReclaimError as err:
            raise HomeAssistantError(f"Command not sent to the Reclaim: {err}") from err

    def set_update_interval(self, seconds: int) -> None:
        """Adjust the update interval."""

        # timer is already correct
        if self._cancel_updates and self._poll_seconds == seconds:
            return

        # cancel existing timer and start a new one
        if self._cancel_updates:
            self._cancel_updates()

        self._cancel_updates = async_track_time_interval(
            self.hass,
            self._async_request_update,
            timedelta(seconds=seconds),
            cancel_on_shutdown=True,
        )
        self._poll_seconds = seconds

    async def _async_request_update(self, _):
        if self._poll_seconds == STARTUP_INTERVAL:
            self._startup_requests += 1
            if self._startup_requests >= STARTUP_REQUESTS:
                self.set_update_interval(SLOW_INTERVAL)
        await self.api.request_update()

    async def shutdown(self):
        """Stop polling and shutdown the API."""
        if self._cancel_updates:
            self._cancel_updates()
            self._cancel_updates = None
        if self._cancel_stale:
            self._cancel_stale()
            self._cancel_stale = None
        if self.api:
            await self.api.disconnect()
