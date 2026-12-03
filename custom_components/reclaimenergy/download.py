"""Download exported CSV files through Home Assistant."""

from datetime import timedelta
import os
import re
from urllib.parse import quote

from aiohttp import web

from homeassistant.components import persistent_notification
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

EXPORT_FOLDER = "reclaim_export"
LINK_LIFETIME = timedelta(hours=1)
URL_BASE = f"/api/{DOMAIN}/export"
# only the names the export action writes, so nothing else can be requested
FILE_NAME = re.compile(r"history\d*_\d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d(_faults)?\.csv")


class ExportDownloadView(HomeAssistantView):
    """Serve an exported file to a signed in user or a signed link."""

    url = URL_BASE + "/{filename}"
    name = f"api:{DOMAIN}:export"
    requires_auth = True

    async def get(self, request: web.Request, filename: str) -> web.StreamResponse:
        """Return the file as a download."""
        hass = request.app["hass"]
        path = hass.config.path(EXPORT_FOLDER, filename)
        if not FILE_NAME.fullmatch(filename) or not await hass.async_add_executor_job(
            os.path.isfile, path
        ):
            raise web.HTTPNotFound
        return web.FileResponse(
            path,
            headers={
                "Content-Type": "text/csv; charset=utf-8",
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )


@callback
def async_add_links(hass: HomeAssistant, results: list[dict]) -> None:
    """Add expiring download links to the results and show them in a notification."""
    lines = []
    for result in results:
        for kind, label, count in (
            ("history", "Readings", result["rows"]),
            ("faults", "Fault log", result["faults"]),
        ):
            filename = os.path.basename(result[f"{kind}_file"])
            url = async_sign_path(
                hass,
                f"{URL_BASE}/{quote(filename)}",
                LINK_LIFETIME,
                use_content_user=True,
            )
            result[f"{kind}_url"] = url
            # a target stops the frontend treating the link as one of its pages
            lines.append(
                f'- <a href="{url}" target="_blank">{label}</a> ({count} rows)'
            )
    persistent_notification.async_create(
        hass,
        "\n".join([*lines, "", "These links work for one hour."]),
        title="Reclaim history export",
        notification_id=f"{DOMAIN}_export",
    )
