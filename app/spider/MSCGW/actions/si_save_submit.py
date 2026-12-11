"""MSCGW SI 保存、预览下载与提交。"""

from __future__ import annotations

import re
import time
from datetime import datetime
from typing import TYPE_CHECKING, Any

from app.core.task.errors import BusinessError
from app.spider.MSCGW import selectors

if TYPE_CHECKING:
    from app.spider.MSCGW.tasks.mscgw_si import MscgwSiTask


class SiSaveSubmitMixin:
    """封装 SI 保存、预览下载和直接提交。"""

    def _build_draft_file_stem(self: "MscgwSiTask") -> str:
        safe_queue_name = re.sub(r"[^A-Za-z0-9_-]+", "_", self.context.queue_name).strip("_") or "task"
        safe_job_no = re.sub(r"[^A-Za-z0-9_-]+", "_", str(self.job_no)).strip("_") or "unknown"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{safe_queue_name}_{safe_job_no}_{timestamp}"

    def save_submit(self: "MscgwSiTask") -> None:
        if self.splitOrConsolidatedBill:
            # raise BusinessError("并单拆单还未支持保存提交 请通知RPA处理")
            self.si_shadow.click(selectors.FREE_SAVE_BOOKING_BTN, name="保存按钮")
            is_save_success = self.si_shadow._find(
                selectors.SAVE_SUCCESS_MSG, name="保存成功消息", timeout=60, required=False
            )
            if not is_save_success:
                raise BusinessError("等待保存成功消息60s失败 拆并单保存失败")
            self.logger.success(f"截单保存成功")
            self.si_shadow.click(selectors.SAVE_SUCCESS_OK, name="保存成功确认按钮",by_js=True)
            self.page.wait.doc_loaded()
            self.si_shadow = self.dom.get_shadow_root(selectors.FREE_ESI_SHADOW, timeout=20)
            preview_clicked = False
            for _ in range(40):
                preview_btn = self.si_shadow._find(selectors.PREVIEW_BTN, name="预览按钮", timeout=1, required=False)
                if preview_btn and preview_btn.states.is_enabled:
                    time.sleep(2)
                    preview_btn.click()
                    preview_clicked = True
                    break
                time.sleep(1)
            if preview_clicked:
                for _ in range(60):
                    download_preview_btn = self.si_shadow._find(
                        selectors.DOWNLOAD_PREVIEW_BTN, name="下载预览按钮", timeout=1, required=False
                    )
                    if download_preview_btn and download_preview_btn.states.is_enabled:
                        file_path = self.dom.click_to_download(
                            download_preview_btn,
                            rename=self._build_draft_file_stem(),
                            name="下载预览按钮",
                        )
                        self.attachments.append(file_path)
                        break
                    time.sleep(1)
                else:
                    raise BusinessError("保存草稿件成功后等待60s下载预览按钮未可用 请勿重新发起任务!!!")
                self.si_shadow.click(selectors.DOWNLOAD_CLOSE_BTN, name="关闭下载预览按钮")
            else:
                self.attachments.append(self.download_draft_attachment(self.content.get("carrierBookingNumber")))
                # self.get_server_free_draft()
            if self.context.rpa_operate == "SUBMIT_DIRECT":
                self.si_shadow.click(selectors.FREE_SUBMIT_BOOKING_BTN, name="提交按钮",by_js=True)
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    submit_error = self.si_shadow._find(
                        selectors.FREE_SUBMIT_ERROR_MSG, name="无法提交提示", timeout=0, required=False
                    )
                    if submit_error and submit_error.states.is_displayed:
                        raise BusinessError("拆并单提交失败：Unable to Submit，请检查必填字段或校验提示")
                    submit_confirm = self.si_shadow._find(
                        selectors.FREE_SUBMIT_CONFIRM_MSG, name="提交代理确认弹窗", timeout=0, required=False
                    )
                    if submit_confirm and submit_confirm.states.is_displayed:
                        break
                    time.sleep(0.5)
                else:
                    raise BusinessError("等待提交确认弹窗30s未出现，拆并单提交失败")
                self.si_shadow.click(selectors.FREE_SUBMIT_OK, name="提交成功确认按钮")
                is_submit_success = self.si_shadow._find(
                    selectors.SUBMIT_SUCCESS_MSG, name="提交成功消息", timeout=60, required=False
                )
                if not is_submit_success:
                    raise BusinessError("等待提交成功消息60s位出现并拆单提交失败  请勿重新发起任务!!!")
            return

        self.si_shadow.click(selectors.SAVE_BOOKING_BTN, name="保存按钮")
        is_save_success = self.si_shadow._find(
            selectors.SAVE_SUCCESS_MSG, name="保存成功消息", timeout=60, required=False
        )
        if not is_save_success:
            raise BusinessError("等待保存成功消息60s失败 截单保存失败")
        self.si_shadow.click(selectors.SAVE_SUCCESS_OK, name="保存成功确认按钮", by_js=True)
        self.page.wait.doc_loaded()
        self.si_shadow = self.dom.get_shadow_root(selectors.SI_SHADOW, timeout=20)
        for _ in range(120):
            preview_btn = self.si_shadow._find(selectors.PREVIEW_BTN, name="预览按钮", timeout=1, required=False)
            if preview_btn and preview_btn.states.is_enabled:
                time.sleep(2)
                preview_btn.click()
                break
            time.sleep(1)
        else:
            raise BusinessError("保存草稿件成功后等待120s页面刷新后预览按钮未可用  请勿重新发起任务!!!")
        for _ in range(60):
            download_preview_btn = self.si_shadow._find(
                selectors.DOWNLOAD_PREVIEW_BTN, name="下载预览按钮", timeout=1, required=False
            )
            if download_preview_btn and download_preview_btn.states.is_enabled:
                file_path = self.dom.click_to_download(
                    download_preview_btn,
                    rename=self._build_draft_file_stem(),
                    name="下载预览按钮",
                )
                self.attachments.append(file_path)
                break
            time.sleep(1)
        else:
            raise BusinessError("保存草稿件成功后等待60s下载预览按钮未可用 请勿重新发起任务!!!")
        self.si_shadow.click(selectors.DOWNLOAD_CLOSE_BTN, name="关闭下载预览按钮",required=False)
        if self.context.rpa_operate == "SUBMIT_DIRECT":
            self.si_shadow.click(selectors.SUBMIT_BTN, name="提交按钮",by_js=True)
            is_submit_success = self.si_shadow._find(
                selectors.SUBMIT_SUCCESS_MSG, name="提交成功消息", timeout=30, required=False
            )
            if not is_submit_success:
                raise BusinessError("等待提交成功消息60s未出现截单提交失败  请勿重新发起任务!!!")

    def get_server_free_draft(self):
        """获取服务草稿件"""
        self.logger.info(f"开始获取服务草稿件 {self.content.get('carrierBookingNumber')}")
        account = str(self.website_info.get("websiteAccount") or "").strip()
        password = str(self.website_info.get("websitePassword") or "").strip()
        response = self.http.request(
            "POST",
            selectors.ATTACHMENT_API_URL,
            json={
                "websiteAccount": account,
                "websitePassword": password,
                "bookingNumbers": self.content.get("carrierBookingNumber"),
            },
            timeout=80,
        )
        try:
            result: dict[str, Any] = response.json()
        except ValueError as exc:
            raise BusinessError("获取服务草稿件失败 请勿重新发起任务!!!") from exc
        if result.get("code") != 200:
            message = str(result.get("message") or "未知错误")
            raise BusinessError(f"获取服务草稿件失败 请勿重新发起任务!!! {message}")
        file_info = result.get("data") or {}
        self.attachments.append({
            "fileName": file_info["filename"],
            "type": "DRAFT",
            "fileObjectName": file_info["objectName"],
        })
