"""Credentials stay out of the log and the attributes, and are checked during setup."""

from __future__ import annotations

import importlib.util
import json
import logging
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests
from aiohttp import ClientConnectionError, ClientResponseError, InvalidURL, RequestInfo
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.selector import TextSelector
from multidict import CIMultiDict, CIMultiDictProxy
from pytest_homeassistant_custom_component.common import MockConfigEntry
from yarl import URL

from custom_components.clublog import config_flow, coordinator
from custom_components.clublog.binary_sensor import ClubLogApiStatusSensor
from custom_components.clublog.const import DOMAIN

SECRETS = ("SECRET-KEY", "SECRET-PASS", "someone@example.com", "someone%40example.com")
ACCOUNT = {
    "callsign": "W1AW",
    "api_key": "SECRET-KEY",
    "email": "someone@example.com",
    "app_password": "SECRET-PASS",
}


def _leaks(text: str) -> bool:
    return any(secret in text for secret in SECRETS)


class FakeSession:
    """Answers like aiohttp, including the errors that carry the full address."""

    def __init__(self, status=200, body=None, error=None):
        self.status, self.body, self.error, self.calls = status, body, error, []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, params))
        full = URL(url).with_query(params)
        session = self

        class Response:
            async def __aenter__(self):
                if session.error:
                    raise session.error(full)
                return self

            async def __aexit__(self, *_):
                return False

            def raise_for_status(self):
                if session.status >= 400:
                    info = RequestInfo(full, "GET", CIMultiDictProxy(CIMultiDict()), full)
                    raise ClientResponseError(info, (), status=session.status, message="Nope")

            async def json(self, content_type=None):
                return json.loads(session.body) if isinstance(session.body, str) else session.body

        return Response()


FAILURES = {
    "server error": ({"status": 500}, "HTTP 500"),
    "refused": ({"status": 401}, "HTTP 401"),
    "address in the error": (
        {"error": lambda url: InvalidURL(url)}, "Could not connect to ClubLog (InvalidURL)"),
    "no connection": (
        {"error": lambda url: ClientConnectionError(str(url))},
        "Could not connect to ClubLog (ClientConnectionError)"),
    "timeout": ({"error": lambda url: TimeoutError(str(url))}, "ClubLog did not answer in time"),
    "not JSON": ({"body": "Invalid SECRET-KEY"}, "ClubLog's answer could not be read"),
    "a bug": ({"error": lambda url: KeyError(str(url))}, "Unexpected error (KeyError)"),
}


def test_the_raw_error_would_leak() -> None:
    """If this fails, the tests below no longer prove anything."""
    url = URL("https://clublog.org/x").with_query(api="SECRET-KEY")
    info = RequestInfo(url, "GET", CIMultiDictProxy(CIMultiDict()), url)
    assert _leaks(str(ClientResponseError(info, (), status=500)))


@pytest.mark.parametrize(("failure", "text"), FAILURES.values(), ids=FAILURES.keys())
async def test_no_credentials_in_log_or_attributes(
    hass, caplog, monkeypatch, failure, text
) -> None:
    caplog.set_level(logging.DEBUG)
    session = FakeSession(**failure)
    monkeypatch.setattr(coordinator, "async_get_clientsession", lambda _hass: session)
    entry = MockConfigEntry(domain=DOMAIN, data=ACCOUNT)
    entry.add_to_hass(hass)
    coord = coordinator.ClubLogCoordinator(hass, entry)

    await coord.async_refresh()

    assert any(_leaks(str(params)) for _url, params in session.calls)
    data = coord._data
    assert set(data.last_error.values()) == {text}
    assert set(data.last_error) == set(coordinator.ENDPOINT_INTERVALS)
    attributes = ClubLogApiStatusSensor.extra_state_attributes.fget(
        SimpleNamespace(coordinator=SimpleNamespace(data=data))
    )
    assert attributes["matrix_last_error"] == text
    assert not _leaks(str(attributes))
    assert f"Error fetching matrix (attempt 1): {text}" in caplog.text
    assert not _leaks(caplog.text)


@pytest.fixture
def setup_flow(hass, enable_custom_integrations, monkeypatch):
    """Submit the setup form against a given ClubLog answer."""
    created = []

    async def fake_setup(_hass, entry):
        created.append(entry)
        return True

    monkeypatch.setattr("custom_components.clublog.async_setup_entry", fake_setup)

    async def run(account=ACCOUNT, **answer):
        session = FakeSession(**answer)
        monkeypatch.setattr(config_flow, "async_get_clientsession", lambda _hass: session)
        form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(form["flow_id"], account)
        return result, session

    return run


def _field(result, name):
    return next((key, value) for key, value in result["data_schema"].schema.items() if key == name)


async def test_secrets_are_masked(hass, enable_custom_integrations) -> None:
    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    for name in ("api_key", "app_password"):
        _key, field = _field(form, name)
        assert isinstance(field, TextSelector), name
        assert field.config["type"] == "password", name


async def test_working_account_is_added(setup_flow) -> None:
    typed = {key: f" {value} " for key, value in ACCOUNT.items()} | {"callsign": " w1aw "}
    result, session = await setup_flow(typed, body={"291": {"20m": 1}})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == ACCOUNT
    assert len(session.calls) == 1
    url, params = session.calls[0]
    assert url == "https://clublog.org/json_dxccchart.php"
    assert params["password"] == "SECRET-PASS" and params["call"] == "W1AW"


@pytest.mark.parametrize("empty", ["[]", "{}"])
async def test_account_without_qsos(hass, setup_flow, monkeypatch, empty) -> None:
    result, _session = await setup_flow(body=empty)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    monkeypatch.setattr(coordinator, "async_get_clientsession", lambda _hass: FakeSession(body=empty))
    entry = MockConfigEntry(domain=DOMAIN, data=ACCOUNT)
    entry.add_to_hass(hass)
    coord = coordinator.ClubLogCoordinator(hass, entry)
    await coord.async_refresh()
    assert not coord._data.last_error
    assert coord._data.dxcc_worked_total == 0


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        ({"status": 403}, "invalid_auth"),
        ({"status": 401}, "invalid_auth"),
        ({"status": 500}, "cannot_connect"),
        ({"body": "<html>"}, "cannot_connect"),
        # HTTP 200, but not a DXCC matrix
        ({"body": '"Invalid login"'}, "cannot_connect"),
        ({"body": '{"error": "Invalid login"}'}, "cannot_connect"),
        ({"body": "null"}, "cannot_connect"),
        ({"body": "[1]"}, "cannot_connect"),
        ({"error": lambda url: TimeoutError(str(url))}, "cannot_connect"),
        ({"error": lambda url: ClientConnectionError(str(url))}, "cannot_connect"),
    ],
)
async def test_account_that_does_not_work(setup_flow, caplog, answer, error) -> None:
    caplog.set_level(logging.DEBUG)
    result, session = await setup_flow(**answer)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}
    assert len(session.calls) == 1, "ClubLog blocks addresses that keep failing"
    assert not _leaks(caplog.text)
    # What was typed is kept, but the secrets are not sent back to the browser
    assert _field(result, "callsign")[0].description == {"suggested_value": "W1AW"}
    for name in ("api_key", "app_password"):
        assert not _field(result, name)[0].description


async def test_nothing_is_sent_for_an_invalid_form(setup_flow) -> None:
    result, session = await setup_flow({**ACCOUNT, "callsign": "!!!"})
    assert result["errors"] == {"base": "invalid_callsign"}
    assert not session.calls


@pytest.fixture
def reconfigure(hass, enable_custom_integrations, monkeypatch, caplog):
    """Change the credentials of an account that is running (or not)."""
    caplog.set_level(logging.DEBUG)

    async def run(typed, running=True, **answer):
        session = FakeSession(**answer)
        monkeypatch.setattr(config_flow, "async_get_clientsession", lambda _hass: session)
        monkeypatch.setattr(coordinator, "async_get_clientsession", lambda _hass: FakeSession(body={}))
        loads = []
        real = coordinator.ClubLogCoordinator.__init__

        def spy(self, hass, entry):
            loads.append(dict(entry.data))
            real(self, hass, entry)

        monkeypatch.setattr(coordinator.ClubLogCoordinator, "__init__", spy)
        entry = MockConfigEntry(domain=DOMAIN, data=ACCOUNT, unique_id="W1AW", options={"tracked_bands": ["20m"]})
        entry.add_to_hass(hass)
        if running:
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
            loads.clear()
        form = await entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(form["flow_id"], typed)
        await hass.async_block_till_done()
        assert not _leaks(caplog.text) and "NEW-" not in caplog.text
        assert "report it to the author" not in caplog.text and "update listener" not in caplog.text
        return SimpleNamespace(form=form, result=result, entry=entry, session=session, loads=loads)

    return run


NEW = {"api_key": " NEW-KEY ", "email": "new@example.com", "app_password": " NEW-PASS "}


@pytest.mark.parametrize("running", [True, False])
async def test_reconfigure_replaces_the_credentials(reconfigure, running) -> None:
    done = await reconfigure(NEW, running, body={})
    assert done.result["type"] is FlowResultType.ABORT
    assert done.result["reason"] == "reconfigure_successful"
    new = {"callsign": "W1AW", "api_key": "NEW-KEY", "email": "new@example.com", "app_password": "NEW-PASS"}
    assert dict(done.entry.data) == new
    assert done.entry.options == {"tracked_bands": ["20m"]}
    assert done.loads == [new], "loaded again exactly once"
    assert len(done.session.calls) == 1
    sent = done.session.calls[0][1]
    assert (sent["api"], sent["email"], sent["password"]) == ("NEW-KEY", "new@example.com", "NEW-PASS")


async def test_reconfigure_keeps_what_is_left_empty(reconfigure) -> None:
    done = await reconfigure({"email": "someone@example.com", "app_password": "NEW-PASS", "api_key": " "}, body={})
    assert dict(done.entry.data) == {**ACCOUNT, "app_password": "NEW-PASS"}


async def test_reconfigure_without_changes_still_reloads(reconfigure) -> None:
    done = await reconfigure({"email": "someone@example.com"}, body={})
    assert dict(done.entry.data) == ACCOUNT
    assert done.loads == [ACCOUNT]


@pytest.mark.parametrize(
    ("typed", "answer", "error", "requests_sent"),
    [
        (NEW, {"status": 403}, "invalid_auth", 1),
        (NEW, {"status": 500}, "cannot_connect", 1),
        ({**NEW, "email": " "}, {"body": {}}, "email_required", 0),
    ],
)
async def test_failed_reconfigure_changes_nothing(reconfigure, typed, answer, error, requests_sent) -> None:
    done = await reconfigure(typed, **answer)
    assert done.result["errors"] == {"base": error}
    assert dict(done.entry.data) == ACCOUNT
    assert not done.loads and len(done.session.calls) == requests_sent


async def test_reconfigure_form_shows_no_secrets(reconfigure) -> None:
    done = await reconfigure(NEW, status=403)
    assert _field(done.form, "email")[0].description == {"suggested_value": "someone@example.com"}
    assert _field(done.result, "email")[0].description == {"suggested_value": "new@example.com"}
    for form in (done.form, done.result):
        assert form["description_placeholders"] == {"callsign": "W1AW"}
        for name in ("api_key", "app_password"):
            key, field = _field(form, name)
            assert not key.description and field.config["type"] == "password"


def test_every_error_has_a_text() -> None:
    base = Path(config_flow.__file__).parent
    for name in ("strings.json", "translations/en.json"):
        texts = json.loads((base / name).read_text())["config"]
        assert {"invalid_auth", "cannot_connect", "email_required"} <= set(texts["error"])
        assert "reconfigure_successful" in texts["abort"]
        assert set(texts["step"]["reconfigure"]["data"]) == {"api_key", "email", "app_password"}


# ---------------------------------------------------------------- Docker bridge
@pytest.fixture
def bridge(monkeypatch):
    """The Docker script itself, without MQTT."""
    root = Path(__file__).parent.parent
    for key, value in {
        "MY_CALLSIGN": "W1AW", "CLUBLOG_API_KEY": "SECRET-KEY", "CLUBLOG_EMAIL": "someone@example.com",
        "CLUBLOG_APP_PASSWORD": "SECRET-PASS", "HA_MQTT_BROKER": "127.0.0.1",
    }.items():
        monkeypatch.setenv(key, value)
    client = SimpleNamespace(Client=object)
    monkeypatch.setitem(sys.modules, "paho", SimpleNamespace(mqtt=SimpleNamespace(client=client)))
    monkeypatch.setitem(sys.modules, "paho.mqtt", SimpleNamespace(client=client))
    monkeypatch.setitem(sys.modules, "paho.mqtt.client", client)
    monkeypatch.delitem(sys.modules, "config", raising=False)
    monkeypatch.syspath_prepend(str(root))
    monkeypatch.setattr("signal.signal", lambda *_: None)
    spec = importlib.util.spec_from_file_location("clublog_bridge", root / "clublog-ha-bridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop("config", None)


def _http_error():
    response = requests.Response()
    response.status_code, response.url = 500, "https://clublog.org/x?password=SECRET-PASS"
    response.raise_for_status()


def _raise(err):
    raise err


@pytest.mark.parametrize(
    ("fail", "text"),
    [
        (_http_error, "HTTP 500"),
        (lambda: _raise(requests.ConnectionError("url: /x?password=SECRET-PASS")),
         "Could not connect to ClubLog (ConnectionError)"),
        (lambda: _raise(requests.ReadTimeout("SECRET-PASS")), "ClubLog did not answer in time"),
        (lambda: json.loads("SECRET-PASS"), "ClubLog's answer could not be read"),
        (lambda: _raise(KeyError("SECRET-PASS")), "Unexpected error (KeyError, line "),
    ],
)
def test_docker_bridge_describes_errors_without_credentials(bridge, fail, text) -> None:
    with pytest.raises(Exception) as caught:
        fail()
    described = bridge.describe_error(caught.value)
    assert described.startswith(text)
    assert not _leaks(described)


def test_docker_main_loop_logs_no_credentials(bridge, caplog, monkeypatch) -> None:
    caplog.set_level(logging.DEBUG)
    calls = []

    class Session:
        def get(self, url, params=None, timeout=None):
            calls.append(params)
            if len(calls) == 2:
                bridge.RUNNING = False
            if len(calls) == 1:
                raise requests.ConnectionError(f"Max retries exceeded with url: {url}?{params}")
            response = requests.Response()
            response.status_code, response.url = 500, f"{url}?{params}"
            return response

    monkeypatch.setattr(bridge, "http_session", Session())
    monkeypatch.setattr(bridge, "_process_most_wanted", lambda _c: bridge.fetch_dxcc_matrix())
    monkeypatch.setattr(bridge, "_process_matrix", lambda _c: bridge.fetch_dxcc_matrix())
    monkeypatch.setattr(bridge, "connect_mqtt", lambda: _FakeMqtt())
    clock = [1000.0]
    monkeypatch.setattr(bridge.time, "monotonic", lambda: clock.__setitem__(0, clock[0] + 3) or clock[0])
    monkeypatch.setattr(bridge.time, "sleep", lambda _s: None)
    for name in ("_process_watch", "_process_expeditions", "_process_livestreams", "_process_activity"):
        monkeypatch.setattr(bridge, name, lambda _c: None)

    bridge.main()

    assert len(calls) == 2 and _leaks(str(calls))
    assert "Error fetching most_wanted: Could not connect to ClubLog (ConnectionError)" in caplog.text
    assert "Error fetching matrix: HTTP 500" in caplog.text
    assert not _leaks(caplog.text)


class _FakeMqtt:
    def __getattr__(self, _name):
        return lambda *a, **k: SimpleNamespace(rc=0, wait_for_publish=lambda *a: None)


@pytest.mark.parametrize(
    ("body", "matrix"),
    [('{"291": {"20": 1}}', {"291": {"20": 1}}), ("[]", {}), ("null", None), ("0", None), ('"Invalid login"', None)],
)
def test_docker_matrix_answers(bridge, monkeypatch, body, matrix) -> None:
    response = requests.Response()
    response.status_code, response._content = 200, body.encode()
    monkeypatch.setattr(bridge.http_session, "get", lambda *_, **__: response)
    if matrix is None:
        with pytest.raises(ValueError) as caught:
            bridge.fetch_dxcc_matrix()
        assert bridge.describe_error(caught.value) == "ClubLog's answer could not be read"
    else:
        assert bridge.fetch_dxcc_matrix() == matrix


def test_debug_mode_does_not_log_addresses(bridge, caplog) -> None:
    caplog.set_level(logging.DEBUG)  # what DEBUG_MODE does
    logging.getLogger("urllib3").setLevel(logging.NOTSET)
    spec = importlib.util.spec_from_file_location("again", bridge.__file__)
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    assert not logging.getLogger("urllib3.connectionpool").isEnabledFor(logging.DEBUG)
