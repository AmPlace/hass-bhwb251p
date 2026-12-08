"""BHWB251P stabilized 二元传感器：稳定测量边沿，驱动 BodyMiScale 重算。"""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback):
    async_add_entities([BhwbStabilized(hass.data[DOMAIN][entry.entry_id])])


class BhwbStabilized(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_unique_id = "bhwb251p_stabilized"
    _attr_name = "Stabilized"
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY  # ON=稳定测量

    def __init__(self, coord):
        self.coord = coord

    @property
    def device_info(self):
        return {"identifiers": {(DOMAIN, "bhwb251p")}, "name": "BHWB251P Scale",
                "manufacturer": "Aodehong/Boohee", "model": "BHWB251P"}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.coord.add_listener(self._on_update)

    async def async_will_remove_from_hass(self):
        self.coord.remove_listener(self._on_update)
        await super().async_will_remove_from_hass()

    @callback
    def _on_update(self):
        self.async_write_ha_state()

    @property
    def is_on(self):
        st = getattr(self.coord, "state", None)
        return bool(st and st.stabilized())
