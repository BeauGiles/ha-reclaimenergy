"""Actions for the Reclaim Energy integration."""

from datetime import timedelta

import botocore.exceptions
import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_UNIQUE_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import homeassistant.helpers.config_validation as cv
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .download import EXPORT_FOLDER, ExportDownloadView, async_add_links
from .history import export

EXPORT_SCHEMA = vol.Schema(
    {vol.Optional("start_date"): cv.date, vol.Optional("end_date"): cv.date}
)
DEFAULT_DAYS = 30


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the integration's actions."""

    async def export_history(call: ServiceCall) -> ServiceResponse:
        end = call.data.get("end_date") or dt_util.now().date()
        start = call.data.get("start_date") or end - timedelta(days=DEFAULT_DAYS - 1)
        if start > end:
            raise ServiceValidationError("Start date is after end date")

        entries = [
            entry
            for entry in hass.config_entries.async_entries(DOMAIN)
            if entry.state is ConfigEntryState.LOADED
        ]
        if not entries:
            raise ServiceValidationError("Reclaim Energy is not loaded")

        results = []
        for number, entry in enumerate(entries, start=1):
            # file names are numbered so they never contain the device ID
            name = "history" if len(entries) == 1 else f"history{number}"
            try:
                results.append(
                    await hass.async_add_executor_job(
                        export,
                        hass.config.path(EXPORT_FOLDER),
                        name,
                        entry.data[CONF_UNIQUE_ID],
                        start,
                        end,
                    )
                )
            except (
                botocore.exceptions.BotoCoreError,
                botocore.exceptions.ClientError,
                OSError,
            ) as err:
                raise HomeAssistantError(f"History export failed: {err}") from err

        async_add_links(hass, results)
        return {"exports": results}

    hass.http.register_view(ExportDownloadView)
    hass.services.async_register(
        DOMAIN,
        "export_history",
        export_history,
        schema=EXPORT_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
