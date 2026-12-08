# File: helpers/device_helpers.py
"""Device registry helper functions for ChoreOps.

Functions that construct DeviceInfo objects for Home Assistant's device registry.
All functions here use HA-specific DeviceInfo/DeviceEntryType types.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .. import const

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.helpers.device_registry import DeviceEntry, DeviceRegistry

    from ..coordinator import ChoreOpsDataCoordinator


# ==============================================================================
# Device Info Construction
# ==============================================================================


def get_assignee_device_identifier(config_entry: ConfigEntry, assignee_id: str) -> str:
    """Build a config-entry-scoped assignee device identifier."""
    return f"{config_entry.entry_id}_{assignee_id}"


def get_assignee_device(
    device_registry: DeviceRegistry,
    config_entry: ConfigEntry,
    assignee_id: str,
) -> DeviceEntry | None:
    """Return the assignee device owned by this config entry, if registered.

    Home Assistant 2026.8 added ``async_get_device_by_identifier``, which only
    returns a device owned by the given config entry. It replaces
    ``async_get_device(identifiers=...)``, which is deprecated because device
    identifiers are no longer unique across config entries and stops working in
    Home Assistant 2027.8. Older cores keep the unscoped lookup; the identifier
    already embeds the config entry ID.

    Args:
        device_registry: Home Assistant device registry
        config_entry: Config entry that owns the assignee device
        assignee_id: Internal ID (UUID) of the assignee

    Returns:
        The assignee DeviceEntry, or None if it is not registered
    """
    identifier = (
        const.DOMAIN,
        get_assignee_device_identifier(config_entry, assignee_id),
    )
    get_device_by_identifier = getattr(
        device_registry, "async_get_device_by_identifier", None
    )
    if get_device_by_identifier is not None:
        device: DeviceEntry | None = get_device_by_identifier(
            identifier, config_entry.entry_id
        )
        return device
    return device_registry.async_get_device(identifiers={identifier})


def create_assignee_device_info(
    assignee_id: str,
    assignee_name: str,
    config_entry: ConfigEntry,
    *,
    is_feature_gated_profile: bool = False,
) -> DeviceInfo:
    """Create device info for an assignee profile.

    Args:
        assignee_id: Internal ID (UUID) of the assignee
        assignee_name: Display name of the assignee
        config_entry: Config entry for this integration instance
        is_feature_gated_profile: If True, this profile follows conditional
            feature gating behavior during migration.

    Returns:
        DeviceInfo dict for the assignee device
    """
    # Keep legacy parameter for compatibility; all profiles now use unified model label.
    _ = is_feature_gated_profile

    return DeviceInfo(
        identifiers={
            (const.DOMAIN, get_assignee_device_identifier(config_entry, assignee_id))
        },
        name=f"{assignee_name} ({config_entry.title})",
        manufacturer=const.DEVICE_MANUFACTURER,
        model=const.DEVICE_MODEL_USER_PROFILE,
        entry_type=DeviceEntryType.SERVICE,
    )


def create_assignee_device_info_from_coordinator(
    coordinator: ChoreOpsDataCoordinator,
    assignee_id: str,
    assignee_name: str,
    config_entry: ConfigEntry,
) -> DeviceInfo:
    """Create device info for an assignee profile.

    This is a convenience wrapper around create_assignee_device_info.

    Args:
        coordinator: The ChoreOpsCoordinator instance
        assignee_id: Internal ID (UUID) of the assignee
        assignee_name: Display name of the assignee
        config_entry: Config entry for this integration instance

    Returns:
        DeviceInfo dict for the assignee device
    """
    return create_assignee_device_info(
        assignee_id,
        assignee_name,
        config_entry,
    )


def create_system_device_info(config_entry: ConfigEntry) -> DeviceInfo:
    """Create device info for system/global entities.

    Args:
        config_entry: Config entry for this integration instance

    Returns:
        DeviceInfo dict for the system device
    """
    return DeviceInfo(
        identifiers={(const.DOMAIN, f"{config_entry.entry_id}_system")},
        name=f"System ({config_entry.title})",
        manufacturer=const.DEVICE_MANUFACTURER,
        model=const.DEVICE_MODEL_SYSTEM_CONTROLS,
        entry_type=DeviceEntryType.SERVICE,
    )
