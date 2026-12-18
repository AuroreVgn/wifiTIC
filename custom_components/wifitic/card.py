"""Register the bundled WiFiTIC Lovelace card as a frontend resource."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig

_LOGGER = logging.getLogger(__name__)
CARD_URL = "/wifitic/wifitic-energy-card.js"
CARD_FILE = Path(__file__).parent / "www" / "wifitic-energy-card.js"
_REGISTERED_KEY = "wifitic_card_resource_registered"


def _card_version() -> str:
    """Short hash of the card file: changes whenever the card does."""
    return hashlib.sha256(CARD_FILE.read_bytes()).hexdigest()[:10]


async def async_setup_card(hass) -> None:
    """Expose bundled JS and register the Lovelace resource when supported."""
    if hass.data.get(_REGISTERED_KEY):
        return

    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=False)]
    )
    hass.data[_REGISTERED_KEY] = True

    lovelace = hass.data.get("lovelace")
    resources = getattr(lovelace, "resources", None)
    if resources is None:
        _LOGGER.info("WiFiTIC card available at %s; add Lovelace resource manually", CARD_URL)
        return

    # The version in the URL makes browsers and the companion app fetch the
    # new card after an update, instead of keeping the cached one.
    url = f"{CARD_URL}?v={await hass.async_add_executor_job(_card_version)}"
    try:
        if not resources.loaded:
            await resources.async_load()
        existing = [
            item
            for item in resources.async_items()
            if item.get("url", "").split("?")[0] == CARD_URL
        ]
        if not existing:
            await resources.async_create_item({"res_type": "module", "url": url})
            return
        for item in existing:
            if item.get("url") != url:
                await resources.async_update_item(item["id"], {"res_type": "module", "url": url})
    except Exception:
        _LOGGER.exception(
            "Unable to register WiFiTIC card resource automatically; add %s manually",
            CARD_URL,
        )
