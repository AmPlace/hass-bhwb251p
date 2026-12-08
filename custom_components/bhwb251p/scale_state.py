#!/usr/bin/env python3
"""BHWB251P 同源测量状态机（纯 Python，可离线单测，不依赖 HA）。

职责：把连续的广播解析结果聚合成"一次有效稳定测量"，保证 weight/field2/stabilized
来自同一帧，并产生 stabilized 的 OFF→ON 边沿供 BodyMiScale 触发重算。

阻抗纪律：0x1388=5000 经真机(两次不同体重同值) + 数学(代入BIA公式病态)双重否证，
默认不作为真实阻抗输出；field2 只作审计属性，impedance_ohm 默认 None。
只有 external_verified=True 且 field2 落在合法区间(50-3000)时才当作阻抗。
"""
import time
from dataclasses import dataclass
from typing import Optional
from .scale_protocol import ScaleReading, parse_manufacturer_data

IMPEDANCE_MIN, IMPEDANCE_MAX = 50.0, 3000.0   # BodyMiScale 合法区间
STABLE_HOLD_S = 3.0                            # stabilized ON 保持时长(形成边沿)


@dataclass(frozen=True)
class Measurement:
    """一次同源稳定测量。"""
    weight_kg: float
    field2_raw: int
    impedance_ohm: Optional[float]   # 未标定/非法 → None（绝不伪造）
    frame_hex: str
    company_id: int
    timestamp: float
    impedance_verified: bool


class ScaleState:
    """聚合广播帧 → 同源测量 + stabilized 边沿。无副作用，便于离线测试。

    impedance_divisor: 只有显式给出标定除数(如 10 表示 raw/10=Ω)才尝试换算阻抗；
    None(默认) = 绝不换算、绝不输出阻抗。缩放语义未标定时必须保持 None。
    """

    def __init__(self, impedance_divisor: float = None, clock=None):
        self.impedance_divisor = impedance_divisor
        self._clock = clock or time.time
        self._last_frame: Optional[str] = None
        self._last_measurement: Optional[Measurement] = None
        self._stable_on: bool = False
        self._stable_since: float = 0.0

    def on_advertisement(self, company_id: int, payload: bytes) -> Optional[Measurement]:
        """喂入一帧 manufacturer data；仅当出现新的稳定帧时返回同源测量。"""
        r: Optional[ScaleReading] = parse_manufacturer_data(company_id, payload)
        if r is None:
            return None
        if r.frame_hex == self._last_frame:      # 去重
            return None
        self._last_frame = r.frame_hex
        if not r.stable:                          # 只放行 0x85
            return None

        now = self._clock()
        # 阻抗纪律：只有显式标定除数才换算；结果须落在合法区间
        imp: Optional[float] = None
        if self.impedance_divisor:
            candidate = r.field2_raw / self.impedance_divisor
            if IMPEDANCE_MIN <= candidate <= IMPEDANCE_MAX:
                imp = candidate

        m = Measurement(
            weight_kg=r.weight_kg,
            field2_raw=r.field2_raw,
            impedance_ohm=imp,
            frame_hex=r.frame_hex,
            company_id=r.company_id,
            timestamp=now,
            impedance_verified=(imp is not None),
        )
        self._last_measurement = m
        self._stable_on = True
        self._stable_since = now
        return m

    def stabilized(self, now: float = None) -> bool:
        """stabilized 状态：稳定帧后 ON，保持 STABLE_HOLD_S 后 OFF（形成边沿）。"""
        if not self._stable_on:
            return False
        now = self._clock() if now is None else now
        return (now - self._stable_since) <= STABLE_HOLD_S

    @property
    def last_measurement(self) -> Optional[Measurement]:
        return self._last_measurement
