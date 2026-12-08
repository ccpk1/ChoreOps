"""Tests for the config-entry-scoped assignee device lookup."""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from homeassistant.helpers import device_registry as dr
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.choreops import const
from custom_components.choreops.helpers.device_helpers import (
    get_assignee_device,
    get_assignee_device_identifier,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

DEPRECATION_TEXT = "calls `device_registry.async_get_device`"


@pytest.mark.asyncio
async def test_get_assignee_device_returns_own_entry_device(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """The lookup returns the device of this entry, even if another entry shares it."""
    entry = MockConfigEntry(domain=const.DOMAIN, title="ChoreOps")
    entry.add_to_hass(hass)
    other_entry = MockConfigEntry(domain="other_domain", title="Other")
    other_entry.add_to_hass(hass)

    identifier = (const.DOMAIN, get_assignee_device_identifier(entry, "user-1"))
    device_registry = dr.async_get(hass)
    # Register the other entry's device first so an unscoped lookup would see it
    # before ours.
    other_device = device_registry.async_get_or_create(
        config_entry_id=other_entry.entry_id, identifiers={identifier}
    )
    own_device = device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={identifier},
        name="Alice (ChoreOps)",
    )
    assert own_device.id != other_device.id

    device = get_assignee_device(device_registry, entry, "user-1")

    assert device is not None
    assert device.id == own_device.id
    assert DEPRECATION_TEXT not in caplog.text


@pytest.mark.asyncio
async def test_get_assignee_device_missing_returns_none(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A user without a registered device, or another entry's device, is None."""
    entry = MockConfigEntry(domain=const.DOMAIN, title="ChoreOps")
    entry.add_to_hass(hass)
    second_entry = MockConfigEntry(domain=const.DOMAIN, title="ChoreOps 2")
    second_entry.add_to_hass(hass)

    device_registry = dr.async_get(hass)
    device_registry.async_get_or_create(
        config_entry_id=second_entry.entry_id,
        identifiers={
            (const.DOMAIN, get_assignee_device_identifier(second_entry, "user-1"))
        },
    )

    assert get_assignee_device(device_registry, entry, "user-1") is None
    assert get_assignee_device(device_registry, entry, "unknown-user") is None
    assert DEPRECATION_TEXT not in caplog.text


def test_get_assignee_device_falls_back_on_older_core() -> None:
    """Cores without async_get_device_by_identifier keep the unscoped lookup."""
    entry = SimpleNamespace(entry_id="entry-1")
    expected = SimpleNamespace(id="device-1")
    legacy_registry = MagicMock(spec=["async_get_device"])
    legacy_registry.async_get_device.return_value = expected

    device = get_assignee_device(legacy_registry, entry, "user-1")

    assert device is expected
    legacy_registry.async_get_device.assert_called_once_with(
        identifiers={(const.DOMAIN, "entry-1_user-1")}
    )
