"""Binary sensors for Navien NaviLink combi boilers."""
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, OPERATION_MODE_SPACE_HEATING, get_operation_mode


def _unit_list(channel):
    return channel.channel_status.get("unitInfo", {}).get("unitStatusList", [])


def _space_heating_active(channel):
    """A heating call is in progress (stays on between burner cycles)."""
    return any(
        get_operation_mode(unit.get("operationMode")) == OPERATION_MODE_SPACE_HEATING
        for unit in _unit_list(channel)
    )


def _burner_on(channel):
    """At least one unit is firing, for heating or hot water."""
    return channel.channel_status.get("operationUnitCount", 0) > 0


BINARY_SENSORS = {
    # key: (name, device_class, value function)
    "space_heating_active": ("Space Heating Active", BinarySensorDeviceClass.HEAT, _space_heating_active),
    "burner_on": ("Burner On", BinarySensorDeviceClass.RUNNING, _burner_on),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Navien binary sensors for combi boiler channels."""
    navilink = hass.data[DOMAIN][entry.entry_id]
    entities = []
    for channel in navilink.channels.values():
        if channel.is_combi():
            for key in BINARY_SENSORS:
                entities.append(NavienBinarySensor(navilink, channel, key))
    async_add_entities(entities)


class NavienBinarySensor(BinarySensorEntity):
    """A channel-level on/off state derived from the channel status."""

    def __init__(self, navilink, channel, key):
        self.navilink = navilink
        self.channel = channel
        self.key = key
        self._name, self._device_class, self._value_fn = BINARY_SENSORS[key]

    async def async_added_to_hass(self) -> None:
        """Run when this Entity has been added to HA."""
        self.channel.register_callback(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        """Entity being removed from hass."""
        self.channel.deregister_callback(self.async_write_ha_state)

    @property
    def available(self):
        """Return if the device is online or not."""
        return self.channel.is_available()

    @property
    def device_info(self) -> DeviceInfo:
        """Return device registry information for this entity."""
        return DeviceInfo(
            identifiers = {(DOMAIN, self.navilink.device_info.get("deviceInfo",{}).get("macAddress","unknown") + "_" + str(self.channel.channel_number))},
            manufacturer = "Navien",
            name = self.navilink.device_info.get("deviceInfo",{}).get("deviceName","unknown") + " CH" + str(self.channel.channel_number),
        )

    @property
    def name(self):
        """Return the name of the entity."""
        return "CH" + str(self.channel.channel_number) + " " + self._name

    @property
    def unique_id(self):
        """Return the unique ID of the entity."""
        return self.navilink.device_info.get("deviceInfo",{}).get("macAddress","unknown") + str(self.channel.channel_number) + self.key

    @property
    def device_class(self):
        """Return the class of this entity."""
        return self._device_class

    @property
    def is_on(self):
        """Return true if the condition is active."""
        return self._value_fn(self.channel)
