# BHWB251P 蓝牙体重秤 for Home Assistant

薄荷健康 BHWB251P 蓝牙体重秤 HA 原生集成。被动广播解析（不连接、不配对），兼容 ESPHome Bluetooth Proxy。

> 个人逆向项目。身体成分（体脂/肌肉/基础代谢等）请另装 BodyMiScale 集成，读取本集成的 weight/stabilized 实体计算。

## 功能
- 传感器：体重 kg / 阻抗 Ω（未标定恒不可用）/ field2 原值（审计）
- 二元传感器：stabilized（稳定测量边沿，驱动 BodyMiScale）
- 同源保证：weight 与 field2 来自同一稳定帧（0x85）

## 阻抗纪律
广播第二字段 `0x1388=5000` 经真机（两次不同体重同值）+ 数学（BIA 公式病态）双重否证为固定占位值，
**未做砝码/电极标定前 impedance 恒为不可用**，绝不生成伪体脂数据。

## 安装（HACS 自定义源）
1. HACS → ⋮ → 自定义存储库 → 填 `https://github.com/AmPlace/hass-bhwb251p` → 类别 Integration
2. HACS 搜 "BHWB251P" → 下载 → 重启 HA
3. 设置 → 设备与服务 → 添加集成 → 搜 "BHWB251P Scale"（无需填地址，按广播帧特征识别）
4. 站上秤称重，weight 实体出现真实读数

## BodyMiScale 对接
安装 dckiller51/bodymiscale，配置 weight=`sensor.bhwb251p_weight`、
stabilized=`binary_sensor.bhwb251p_stabilized`、impedance_mode=none（未标定阻抗时）。

## 协议
广播 14B 帧 `6a2c070022112101 WW WW XX XX 00 CC`；company id 673/417；体重 raw/100 kg；末字节 0x85=稳定帧。
