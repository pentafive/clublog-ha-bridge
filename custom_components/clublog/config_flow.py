"""Config flow for ClubLog HA Bridge integration."""

from __future__ import annotations

import logging
import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_API_KEY,
    CONF_APP_PASSWORD,
    CONF_CALLSIGN,
    CONF_EMAIL,
    CONF_TRACKED_BANDS,
    CONF_WANTED_THRESHOLD,
    DEFAULT_TRACKED_BANDS,
    DEFAULT_WANTED_THRESHOLD,
    DOMAIN,
    HF_BANDS,
)

_LOGGER = logging.getLogger(__name__)

CALLSIGN_REGEX = re.compile(r"^[A-Z0-9]{1,3}[0-9][A-Z0-9]{0,4}$", re.IGNORECASE)


class ClubLogConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for ClubLog."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:  # noqa: ARG004
        """Get the options flow for this handler."""
        return ClubLogOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            callsign = user_input.get(CONF_CALLSIGN, "").strip().upper()

            if not CALLSIGN_REGEX.match(callsign):
                errors["base"] = "invalid_callsign"
            elif not user_input.get(CONF_API_KEY):
                errors["base"] = "api_key_required"
            elif not user_input.get(CONF_EMAIL):
                errors["base"] = "email_required"
            elif not user_input.get(CONF_APP_PASSWORD):
                errors["base"] = "app_password_required"
            else:
                await self.async_set_unique_id(callsign)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=f"ClubLog ({callsign})",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CALLSIGN): str,
                    vol.Required(CONF_API_KEY): str,
                    vol.Required(CONF_EMAIL): str,
                    vol.Required(CONF_APP_PASSWORD): str,
                }
            ),
            errors=errors,
        )


class ClubLogOptionsFlow(OptionsFlow):
    """Handle ClubLog options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options

        threshold_options = [
            SelectOptionDict(value="any", label="Any (not worked)"),
            SelectOptionDict(value="unconfirmed", label="Unconfirmed (not QSL/LoTW)"),
            SelectOptionDict(value="unverified", label="Unverified (not LoTW)"),
        ]

        band_options = [
            SelectOptionDict(value=band, label=band.upper())
            for band in HF_BANDS
        ]

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_WANTED_THRESHOLD,
                        default=options.get(
                            CONF_WANTED_THRESHOLD, DEFAULT_WANTED_THRESHOLD
                        ),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=threshold_options,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_TRACKED_BANDS,
                        default=options.get(
                            CONF_TRACKED_BANDS, DEFAULT_TRACKED_BANDS
                        ),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=band_options,
                            multiple=True,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                }
            ),
        )

