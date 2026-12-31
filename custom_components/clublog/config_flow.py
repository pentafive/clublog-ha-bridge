"""Config flow for ClubLog HA Bridge integration."""

from __future__ import annotations

import logging
import re
from typing import Any

import voluptuous as vol
from aiohttp import ClientError, ClientResponseError, ClientTimeout
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CLUBLOG_API_BASE,
    CLUBLOG_MATRIX_ENDPOINT,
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
    USER_AGENT,
)
from .coordinator import describe_error, matrix_params, parse_matrix

_LOGGER = logging.getLogger(__name__)

CALLSIGN_REGEX = re.compile(r"^[A-Z0-9]{1,3}[0-9][A-Z0-9]{0,4}$", re.IGNORECASE)

PASSWORD_FIELD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_CALLSIGN): str,
        vol.Required(CONF_API_KEY): PASSWORD_FIELD,
        vol.Required(CONF_EMAIL): str,
        vol.Required(CONF_APP_PASSWORD): PASSWORD_FIELD,
    }
)


RECONFIGURE_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_API_KEY): PASSWORD_FIELD,
        vol.Required(CONF_EMAIL): str,
        vol.Optional(CONF_APP_PASSWORD): PASSWORD_FIELD,
    }
)


async def check_credentials(hass: HomeAssistant, data: dict[str, Any]) -> str | None:
    """Try the credentials with one request. Return an error key, or None if they work.

    ClubLog can block an address that keeps failing, so this never tries again itself.
    """
    params = matrix_params(
        data[CONF_CALLSIGN],
        data[CONF_API_KEY],
        data[CONF_EMAIL],
        data[CONF_APP_PASSWORD],
    )
    try:
        async with async_get_clientsession(hass).get(
            f"{CLUBLOG_API_BASE}{CLUBLOG_MATRIX_ENDPOINT}",
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=ClientTimeout(total=30),
        ) as resp:
            resp.raise_for_status()
            parse_matrix(await resp.json(content_type=None))
    except (ClientError, TimeoutError, ValueError) as err:
        # Log the description only: the error itself can contain the credentials
        _LOGGER.warning("Could not check the account: %s", describe_error(err))
        if isinstance(err, ClientResponseError) and err.status in (401, 403):
            return "invalid_auth"
        return "cannot_connect"
    return None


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
            user_input = {key: value.strip() for key, value in user_input.items()}
            callsign = user_input.get(CONF_CALLSIGN, "").upper()
            user_input[CONF_CALLSIGN] = callsign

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

                if error := await check_credentials(self.hass, user_input):
                    errors["base"] = error
                else:
                    return self.async_create_entry(
                        title=f"ClubLog ({callsign})",
                        data=user_input,
                    )

        # After an error, keep what was typed except the two secrets
        typed = {
            key: value
            for key, value in (user_input or {}).items()
            if key in (CONF_CALLSIGN, CONF_EMAIL)
        }
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, typed),
            errors=errors,
        )


    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Replace the credentials of an account that is already set up."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        email = entry.data[CONF_EMAIL]

        if user_input is not None:
            # A secret that is left empty stays as it is
            typed = {key: value.strip() for key, value in user_input.items()}
            data = {**entry.data, **{key: value for key, value in typed.items() if value}}
            email = typed[CONF_EMAIL]
            if not email:
                errors["base"] = "email_required"
            elif error := await check_credentials(self.hass, data):
                errors["base"] = error
            else:
                # The update listener reloads a running entry when its data changes
                changed = self.hass.config_entries.async_update_entry(entry, data=data)
                if not (changed and entry.update_listeners):
                    self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_abort(reason="reconfigure_successful")

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                RECONFIGURE_SCHEMA, {CONF_EMAIL: email}
            ),
            description_placeholders={"callsign": entry.data[CONF_CALLSIGN]},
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

