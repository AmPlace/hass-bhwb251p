"""BHWB251P 集成常量。"""
DOMAIN = "bhwb251p"
COMPANY_IDS = (673, 417)  # 0x2A1, 0x1A1 本机实测 manufacturer id

# 实体 key（BodyMiScale 通过实体 id 引用）
WEIGHT = "weight"
IMPEDANCE = "impedance"
FIELD2_RAW = "field2_raw"     # 审计属性，不是阻抗
STABILIZED = "stabilized"

# 同源/稳定窗口（与 BodyMiScale STABILIZED_MEASUREMENT_WINDOW=15s 对齐）
STABLE_HOLD_S = 3.0

# 阻抗标定除数：None=不输出阻抗（默认，安全）
# 只有经砝码/电极对照证实 field2 是阻抗且确定缩放后才配置（如 10 → raw/10=Ω）
CONF_IMPEDANCE_DIVISOR = "impedance_divisor"

ATTR_FRAME_HEX = "frame_hex"
ATTR_COMPANY_ID = "company_id"
ATTR_RECV_TS = "recv_ts"
ATTR_IMPEDANCE_VERIFIED = "impedance_verified"
