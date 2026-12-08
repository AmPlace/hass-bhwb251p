# BHWB251P HA 集成骨架（离线开发，未真机验收）

> 状态：**骨架代码，HA 环境未实测**。遵循 HA First、最小维护面原则。

## 已离线验证（可复用）
- `../../src/scale_protocol.py`：14B 私有帧解析，8 项真机向量单测通过（80.10kg 精确吻合）
- `../../src/scale_state.py`：同源状态机 7 项单测通过——去重、仅 0x85 稳定帧、
  stabilized OFF→ON 边沿、**阻抗纪律（0x1388=5000 默认绝不输出为阻抗）**

## 集成设计
- `manifest.json`：bluetooth matcher（company 673/417, connectable=false）→ 原生兼容 ESPHome Bluetooth Proxy
- 实体：
  - `sensor.bhwb251p_weight`（kg，稳定值）
  - `sensor.bhwb251p_impedance`（Ω，**默认 None=不可用**，标定后才输出）
  - `sensor.bhwb251p_field2_raw`（0x1388 原值，仅审计，**不喂 BodyMiScale**）
  - `binary_sensor.bhwb251p_stabilized`（同源稳定边沿）
- 身体成分计算交给 **BodyMiScale**（不 fork）：weight-only `impedance_mode=none` 可得
  BMI/BMR/内脏脂肪；Block 体脂/肌肉/水分需先标定真实阻抗。

## ⚠️ 需在 HA 环境核对的 API 点（到货后一次性验收）
`__init__.py` 的 coordinator 胶水按 HA 2026.12 `BluetoothProcessorCoordinator` 范式写，
但离线无 HA 无法实测。核对点：
1. `PassiveBluetoothDataProcessor` 的实际构造参数与 `async_start/async_stop` 签名
2. `state`/`last_measurement` 如何挂到 coordinator 供实体读取
3. `SensorDeviceClass.RESISTANCE`/`UnitOfElectricResistance.OHM` 在当前 HA 是否存在
4. 实体更新触发（coordinator listener → `async_write_ha_state`）

## 阻抗纪律（不可绕过）
0x1388=5000 经真机（80.10/81.15kg 两次同为 5000）+ 数学（代入 BIA 公式病态）双重否证为
固定占位值。**未做砝码/电极对照标定前，impedance 实体恒为 None**，不得用它生成体脂数据。

## 现状与 fallback
ESP32 未到货，无法 Bluetooth Proxy 真机验收。当前 `../../src/ha_mqtt_publisher.py`
继续作为无-proxy 环境的只读 fallback（体重 + MQTT Discovery）。
