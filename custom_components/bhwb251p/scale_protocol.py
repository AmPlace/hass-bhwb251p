#!/usr/bin/env python3
"""薄荷健康 BHWB251P 蓝牙体重秤广播协议解析库。

协议来自真机实测（2026-12-05），非推测：
- 设备广播名 `BH`
- Manufacturer Data company id 673 (0x2A1)，有时 417 (0x1A1)
- 14 字节 payload

帧结构（14B，字节索引 0-13）：
    6a 2c 07 00 22 11 21 01 WW WW XX XX 00 CC
    [0..7]  固定前缀 prefix = 6a2c070022112101
    [8..9]  体重 raw，大端 uint16，kg = raw / 100
    [10..11] 第二数值字段（大端 uint16，语义待验证：阻抗/目标/计数字段）
    [12]    固定 00
    [13]    标志/校验：0x84=普通/未稳定，0x85=稳定帧（与第二字段非零同步出现）

验证证据（真机 80.10kg 称重采集 captures/sync-weigh-02.jsonl）：
    raw 0x1f4a=8010 -> 80.10kg（用户报告值，精确吻合）
    raw 0x1f45=8005 -> 80.05kg / 0x1f4f=8015 -> 80.15kg / 0x1f63=8035 -> 80.35kg（称量波动）
稳定标志：末字节 0x85 精确出现在 0x1f4a + 0x1388 帧；未稳为 0x84。
"""
from dataclasses import dataclass
from typing import Optional

PREFIX = bytes.fromhex("6a2c070022112101")
COMPANY_IDS = (673, 417)          # 0x2A1, 0x1A1
WEIGHT_SCALE = 100.0              # raw / 100 = kg（实测 8010 -> 80.10）
FLAG_UNSTABLE = 0x84
FLAG_STABLE = 0x85


@dataclass(frozen=True)
class ScaleReading:
    weight_kg: float
    raw_weight: int
    field2_raw: int
    stable: bool
    frame_hex: str
    company_id: int

    @property
    def field2(self) -> float:
        """第二字段（语义未定）除以 100 的浮点值。"""
        return self.field2_raw / 100.0


def parse_manufacturer_data(company_id: int, data: bytes) -> Optional[ScaleReading]:
    """解析 manufacturer data；非本秤帧返回 None。纯函数，无副作用。"""
    if company_id not in COMPANY_IDS:
        return None
    if len(data) != 14 or data[:8] != PREFIX:
        return None
    raw = (data[8] << 8) | data[9]
    f2 = (data[10] << 8) | data[11]
    flag = data[13]
    stable = (flag == FLAG_STABLE)
    return ScaleReading(
        weight_kg=raw / WEIGHT_SCALE,
        raw_weight=raw,
        field2_raw=f2,
        stable=stable,
        frame_hex=data.hex(),
        company_id=company_id,
    )


def parse_mfg_hex(company_key: str, hexstr: str) -> Optional[ScaleReading]:
    try:
        return parse_manufacturer_data(int(company_key), bytes.fromhex(hexstr))
    except (ValueError, TypeError):
        return None
