"""MSCGW SI 页面导航与地点搜索。"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING

from app.core.task.errors import BusinessError, ElementNotFoundError, ElementOperationError
from app.spider.MSCGW import selectors

if TYPE_CHECKING:
    from DrissionPage._elements.chromium_element import ChromiumElement

    from app.core.page.dom import DomHelper
    from app.spider.MSCGW.tasks.mscgw_si import MscgwSiTask


_EMPTY_BOOKING_MESSAGES = {"no rows", "no results", "no results found", "no bookings found"}


class SiNavigationMixin:
    """封装 SI 各类填单页面的导航及地点选择。"""


    def _goto_navigation(self: "MscgwSiTask") -> None:
        """跳转至导航页面。"""
        if self.blankBill: #空白单
            self._goto_create_shippinginstruction()
        elif self.splitOrConsolidatedBill: #拆并单
            self._goto_free_form_esi()
        else:
            self._goto_shippinginstructions(self.content["bookingNo"])

    def _goto_shippinginstructions(self: "MscgwSiTask", bookingNo: str) -> None:
        """跳转至 Shipping Instructions 填单页面。"""
        last_error = None
        for _ in range(3):
            try:
                self.http.wait_api_finished(
                    selectors.DASHBOARD_GRAPHQL_API,
                    trigger=lambda: self.page.get(selectors.EBOOKINGS_URL),
                    name="查询booking列表接口"
                )
                break
            except Exception as exc:
                last_error = exc
        else:
            raise BusinessError("booking列表查询失败") from last_error

        self._dismiss_booking_cookie_banner()
        self.dom.input_text(selectors.BOOKING_SEARCH_INPUT, bookingNo, "搜索框", timeout=10)
        previous_empty_overlay = self._booking_empty_overlay()
        self.dom.click(selectors.SEARCH_BUTTON, "搜索按钮")
        row = self._wait_for_booking_result(bookingNo, previous_empty_overlay)
        page_status = row.get_text(selectors.BOOKING_ROW_STATUS, "Booking Status", required=False)
        if page_status != "Confirmed":
            raise BusinessError(f"{bookingNo} 状态不是Confirmed,页面值为{page_status}")
        row.click(selectors.BOOKING_ROW_BUTTON, "跳转填单页面")
        self._wait_for_shippinginstructions()

    def _dismiss_booking_cookie_banner(self: "MscgwSiTask") -> None:
        button = self.dom._find(selectors.COOKIE_ACCEPT_ALL_BUTTON, timeout=2, required=False)
        if not button or not button.states.is_displayed:
            button = self.dom._find(selectors.COOKIE_ACCEPT_BUTTON, timeout=0, required=False)
        if button and button.states.is_displayed:
            button.click()

        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            prompts = self.dom._find_eles(selectors.COOKIE_BOOKINGS_PROMPT, timeout=0, required=False)
            if not any(
                prompt.states.is_displayed and prompt.run_js("return this.getClientRects().length > 0;")
                for prompt in prompts
            ):
                return
            time.sleep(0.25)
        raise ElementOperationError("MSC Bookings Cookie 弹窗未关闭")

    def _booking_empty_overlay(self: "MscgwSiTask") -> tuple[ChromiumElement, str] | None:
        overlay = self.dom._find(selectors.BOOKING_GRID_OVERLAY, timeout=0, required=False)
        if overlay and overlay.states.is_displayed:
            message = overlay.text.strip().rstrip(".").casefold()
            if message in _EMPTY_BOOKING_MESSAGES:
                return overlay, message
        return None

    def _wait_for_booking_result(
        self: "MscgwSiTask", booking_no: str, previous_empty_overlay: tuple[ChromiumElement, str] | None
    ) -> DomHelper:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            for row in self.dom._find_eles(selectors.BOOKING_ROWS, timeout=0, required=False):
                number = row.ele(selectors.BOOKING_ROW_NUMBER, timeout=0)
                if number and number.text.strip() == booking_no and row.states.is_displayed:
                    return self.dom._clone(row)
            time.sleep(0.25)

        # 给目标行留出渲染时间，避免把刷新过程中的空列表误报为无结果。
        empty_overlay = self._booking_empty_overlay()
        if empty_overlay and empty_overlay != previous_empty_overlay:
            raise BusinessError(f"MSC 订舱搜索查无结果：{booking_no}")
        raise ElementNotFoundError(f"MSC 订舱搜索页面结果等待超时：{booking_no}")

    def _goto_create_shippinginstruction(self: "MscgwSiTask") -> None:
        """跳转至空白提单页面。"""
        self.page.get(selectors.CREATE_SHIPPING_INSTRUCTIONS_URL)
        self.page._wait_loaded()
        self.dom.input_text(selectors.CREATE_BOOKING_INPUT, self.content["bookingNo"], "Booking Number")
        self.http.wait_api_finished(
            selectors.CHECK_BOOKING_API,
            trigger=lambda: self.dom.click(selectors.CREATE_CHECK_BOOKING_BTN),
            name="校验booking接口"
        )
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            create_btn = self.dom._find(selectors.CREATE_BOOKING_BTN, required=False, timeout=0)
            if create_btn and create_btn.states.is_clickable:
                create_btn.click()
                self._wait_for_shippinginstructions()
                return
            reset_create_btn = self.dom._find(selectors.RESET_CREATE_BOOKING_BTN, required=False, timeout=0)
            if reset_create_btn and reset_create_btn.states.is_clickable:
                reset_create_btn.click()
                time.sleep(1)
                self.dom.click(selectors.RESET_CREATE_SUBMIT, name="确认重置创建")
                self.dom.click(selectors.RESET_CREATE_CANCEL, name="取消弹窗", required=False)
                self._wait_for_shippinginstructions()
                return
            time.sleep(0.25)

        no_booking = self.dom._find(selectors.CHECK_NO_BOOKING, required=False)
        if no_booking:
            raise BusinessError(f"单号{self.content.get('bookingNo')} 不存在")
        error_doms = self.dom._find_eles(selectors.CHECK_ERROR_LI, required=False) or []
        error_msgs = [
            (getattr(dom, "text", "") or "").strip()
            for dom in error_doms
            if (getattr(dom, "text", "") or "").strip()
        ]
        if error_msgs:
            raise BusinessError(f"单号{self.content.get('bookingNo')}已创建,错误信息为{error_msgs}")
        else:
            raise BusinessError(f"创建空白单页面异常")

    def _goto_free_form_esi(self: "MscgwSiTask") -> None:
        """跳转至拆单/并单页面。"""
        self.page.get(selectors.FREE_FORM_ESI_URL)
        self._wait_for_shippinginstructions(selectors.FREE_FORM_ESI_URL)

    def _wait_for_shippinginstructions(
        self: "MscgwSiTask", target_url: str = selectors.SHIPPING_INSTRUCTIONS_URL
    ) -> None:
        """在同一时间预算内等待目标 URL 和表单。"""
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            url = str(getattr(self.page, "url", "") or "")
            if target_url in url:
                self.dom._find(
                    "css:#documents", timeout=max(0, deadline - time.monotonic()), name="等待填单页面加载"
                )
                return
            time.sleep(0.25)
        raise BusinessError("MSC 未在 60 秒内跳转至 填单页面")

    def search_location_select(
        self: "MscgwSiTask",
        location: str,
        value: str,
        url: str,
        operationName: str,
        name: str = "选择loaction",
    ) -> None:
        """搜索并选择地点。"""
        target_text = str(value).strip()
        if not target_text:
            raise ElementNotFoundError(f"{name}目标值为空")

        normalize = lambda text: re.sub(r"\s+", " ", str(text or "")).strip().casefold()
        if not any(char.isalnum() for char in target_text):
            raise ElementNotFoundError(f"{name}目标值不包含可搜索单词：{target_text}")

        element = self.si_shadow._find(location, name)
        expected_value = str(value)
        if str(element.value or "") == expected_value:
            return True
        element.click()

        # 先输入前三个字符，让页面初始化搜索校验，再追加第四个字符触发查询。
        if len(target_text) > 3:
            element.input(target_text[:3], clear=True)

        search_keywords = []
        search_length = min(4, len(target_text))
        for attempt in range(6):
            search_keyword = target_text[:search_length]
            search_keywords.append(search_keyword)
            self.logger.info(f"搜索并选择{name}，搜索关键词：{search_keyword}")
            append_fourth_character = attempt == 0 and len(target_text) > 3
            self.http.wait_api_finished(
                url=url,
                method=("POST",),
                trigger=lambda keyword=search_keyword, append=append_fourth_character: element.input(
                    keyword[3:] if append else keyword, clear=not append
                ),
                request_params={"operationName": operationName},
                timeout=20,
                required=False,
            )
            for option in self.si_shadow._find_eles(selectors.DIALOG_LOCATION_OPTION, required=False):
                if normalize(option.text) != normalize(target_text):
                    continue
                option.click()
                self.page.run_js("arguments[0].blur();", element)
                self.logger.info(f"选择{name}: {target_text}")
                return True

            if search_length >= len(target_text):
                break
            search_length += 1
            while search_length < len(target_text) and not target_text[search_length - 1].isalpha():
                search_length += 1

        raise ElementNotFoundError(
            f"{name}选项不存在：{target_text}；已尝试搜索：{'；'.join(search_keywords)}"
        )
