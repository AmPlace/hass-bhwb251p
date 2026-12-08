"""Config flow：体重秤无需填地址（按广播帧特征识别），只需确认。"""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN


class BhwbConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None) -> FlowResult:
        if user_input is not None:
            # 单一设备：按 domain 唯一，避免重复添加
            await self.async_set_unique_id("bhwb251p")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="BHWB251P Scale", data={})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))
