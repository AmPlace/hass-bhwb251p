"""薄荷健康 BHWB251P 蓝牙体重秤 HA 集成（HA First 最小 custom_component）。

架构：HA 官方 bluetooth 集成被动广播回调 → 同源状态机 → 实体。
- 不连设备、不写、无 PyPI 依赖、无独立服务/DB/MQTT publisher。
- 兼容 ESPHome Bluetooth Proxy（走官方 bluetooth 集成）。
- 身体成分计算交给 BodyMiScale（本组件只产出 weight/impedance/stabilized 实体）。

HA API 已对照 2026.2 实际容器源码核对。
"""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, CALLBACK_TYPE
from homeassistant.const import Platform
from homeassistant.components.bluetooth import (
    async_register_callback,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)

from .const import DOMAIN, COMPANY_IDS
from .scale_state import ScaleState

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


class ScaleCoordinator:
    """轻量状态容器：持有 ScaleState + 可写 state 的实体更新回调。"""

    def __init__(self, hass: HomeAssistant, impedance_divisor=None):
        self.hass = hass
        self.state = ScaleState(impedance_divisor=impedance_divisor)
        self._listeners = []

    def add_listener(self, cb):
        self._listeners.append(cb)

    def remove_listener(self, cb):
        if cb in self._listeners:
            self._listeners.remove(cb)

    def on_advertisement(self, info: BluetoothServiceInfoBleak, change):
        """被动广播回调：解析 manufacturer data，喂同源状态机，通知实体。"""
        for cid, payload in (info.manufacturer_data or {}).items():
            if cid not in COMPANY_IDS:
                continue
            m = self.state.on_advertisement(cid, bytes(payload))
            if m is None:
                continue  # 非本秤帧 / 未稳定帧 / 重复帧
            _LOGGER.debug("BHWB251P 稳定测量 %.2fkg field2=%d imp=%s",
                          m.weight_kg, m.field2_raw, m.impedance_ohm)
            for cb in list(self._listeners):
                cb()
            return


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    divisor = entry.options.get("impedance_divisor")
    coord = ScaleCoordinator(hass, impedance_divisor=divisor)

    # 按 company id 订阅被动广播（matcher key 为 manufacturer_id）
    unsubs: list[CALLBACK_TYPE] = []
    for cid in COMPANY_IDS:
        unsubs.append(async_register_callback(
            hass, coord.on_advertisement, {"manufacturer_id": cid},
            BluetoothScanningMode.PASSIVE,
        ))

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coord
    entry.runtime_data = coord
    entry.async_on_unload(lambda: [u() for u in unsubs])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return ok
