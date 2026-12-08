"""BHWB251P 传感器：体重 / 阻抗(未标定为 None) / field2 原值(审计)。

阻抗纪律：0x1388=5000 被真机+数学双重否证为固定占位值，未标定前
impedance 恒 None，绝不生成伪体脂数据。
"""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfMass, UnitOfElectricResistance
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (DOMAIN, ATTR_FRAME_HEX, ATTR_COMPANY_ID, ATTR_RECV_TS,
                    ATTR_IMPEDANCE_VERIFIED)


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback):
    coord = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        BhwbWeightSensor(coord),
        BhwbImpedanceSensor(coord),
        BhwbField2Sensor(coord),
    ])


class _Base(SensorEntity):
    _attr_has_entity_name = True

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
    def state(self):
        # HA 2026.2 Entity.state 是 cached_property，会缓存初始 None；显式覆盖
        return self.native_value

    def _m(self):
        st = getattr(self.coord, "state", None)
        return getattr(st, "last_measurement", None) if st else None


class BhwbWeightSensor(_Base):
    _attr_unique_id = "bhwb251p_weight"
    _attr_name = "Weight"
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_device_class = SensorDeviceClass.MASS
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        m = self._m()
        return round(m.weight_kg, 2) if m else None

    @property
    def extra_state_attributes(self):
        m = self._m()
        return {ATTR_FRAME_HEX: m.frame_hex, ATTR_COMPANY_ID: m.company_id,
                ATTR_RECV_TS: m.timestamp} if m else {}


class BhwbImpedanceSensor(_Base):
    """未标定/非法时 None（绝不伪造），喂 BodyMiScale 用。"""
    _attr_unique_id = "bhwb251p_impedance"
    _attr_name = "Impedance"
    _attr_native_unit_of_measurement = UnitOfElectricResistance.OHM
    _attr_device_class = SensorDeviceClass.RESISTANCE
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        m = self._m()
        return m.impedance_ohm if m else None

    @property
    def extra_state_attributes(self):
        m = self._m()
        return {ATTR_IMPEDANCE_VERIFIED: bool(m and m.impedance_verified)} if m else {}


class BhwbField2Sensor(_Base):
    """字节10-11原值，仅审计；不是阻抗。"""
    _attr_unique_id = "bhwb251p_field2_raw"
    _attr_name = "Field2 raw (audit only)"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        m = self._m()
        return m.field2_raw if m else None
