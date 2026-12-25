"""签单及打印中的保函填单；只上传文件，不点击弹窗确定。"""

from __future__ import annotations

import time
from pathlib import Path
from typing import TYPE_CHECKING


from app.core.task.errors import BusinessError, ElementOperationError, FormValidationError
from app.spider.SNLWY import selectors
if TYPE_CHECKING:
    from app.spider.SNLWY.tasks.snlwy_si_loi import SnlwySiLoiTask

class SiLoiMixin:
    """查询提单、检查操作入口、选择类型并按数量续传附件。"""

    def _validate_loi_input(self: "SnlwySiLoiTask") -> tuple[str, dict[str, list[dict]]]:
        if not isinstance(self.content, dict):
            raise BusinessError("下发 content 必须是对象")
        bl_no = self.content.get("blNo")
        if not isinstance(bl_no, str) or not bl_no.strip():
            raise BusinessError("下发 blNo 必须是非空字符串")
        files = self.content.get("logFileList")
        if not isinstance(files, list) or not files:
            raise BusinessError("下发 logFileList 必须是非空列表")
        groups = {}
        for index, item in enumerate(files):
            if not isinstance(item, dict):
                raise BusinessError(f"第{index + 1}个保函附件必须是对象")
            for key in ("fileType", "filename", "objectName"):
                if not isinstance(item.get(key), str) or not item[key].strip():
                    raise BusinessError(f"第{index + 1}个保函附件缺少{key}")
            filename = item["filename"]
            if Path(filename).name != filename or "\\" in filename or filename in {".", ".."}:
                raise BusinessError("保函附件filename必须是文件名")
            groups.setdefault(item["fileType"].strip(), []).append(item)
        return bl_no.strip(), groups

    def _wait_loi(self: "SnlwySiLoiTask", predicate, message: str, timeout: float = 30):
        deadline = time.monotonic() + timeout
        while True:
            result = predicate()
            if result:
                return result
            if time.monotonic() >= deadline:
                raise FormValidationError(message)
            time.sleep(0.2)

    def _loi_dialog(self: "SnlwySiLoiTask"):
        dialog = self.dom._find(selectors.LOI_DIALOG, "保函上传弹窗", required=False, timeout=0)
        if not dialog:
            return None
        # 弹窗关闭后仍保留节点，隐藏的是祖先遮罩。
        visible = dialog.run_js("""
            const overlay = this.closest('.el-overlay') || this;
            return getComputedStyle(overlay).display !== 'none'
                && getComputedStyle(overlay).visibility !== 'hidden'
                && this.getClientRects().length > 0;
        """)
        return dialog if visible else None

    def _open_loi_dialog(self: "SnlwySiLoiTask", bl_no: str) -> bool:
        """取消遗留弹窗后重新查询目标提单，不复用未提交弹窗。"""
        self._cancel_loi_upload_dialog()
        if self._hash_path(self._page_url()) != self._hash_path(selectors.SIGN_PRINT_URL):
            result = self.http.wait_api_finished(
                selectors.SIGN_PRINT_LIST_API,
                trigger=lambda: self.page.get(selectors.SIGN_PRINT_URL),
                name="签单及打印初始化", timeout=60,
            )
            self._check_loi_response(result)
        self._wait_loi_search_ready()
        # 包含已签发数据，避免沿用之前选中的待签单页签而漏查。
        tab = self.dom._find(selectors.LOI_ALL_TAB, "全部提单")
        if tab.attr("aria-selected") != "true":
            result = self.http.wait_api_finished(
                selectors.SIGN_PRINT_LIST_API, trigger=tab.click,
                name="切换全部提单", timeout=60,
            )
            self._check_loi_response(result)
        self._wait_loi_search_ready()
        if self.dom.get_text(selectors.LOI_SEARCH_TYPE, "查询类型").strip() != "提单号":
            self.dom.select_by_word(selectors.LOI_SEARCH_TYPE, "提单号",
                                    selectors.ELEMENT_SELECT_OPTIONS, name="查询类型")
        self.dom.input_text(selectors.LOI_SEARCH_INPUT, bl_no, "保函提单号")
        self._wait_loi_search_ready()
        result = self.http.wait_api_finished(
            selectors.SIGN_PRINT_LIST_API,
            trigger=lambda: self._wait_loi_search_ready().click(),
            request_params={"blNo": bl_no}, name="查询保函提单", timeout=60,
        )
        self._check_loi_response(result)
        self._wait_loi_search_ready()
        row = selectors.loi_row_selector(bl_no)
        if not self.dom._find(row, "目标提单行", required=False, timeout=5):
            raise BusinessError("该单号 无法上传保函 请确认")
        if self.dom._find(
            row + "//*[normalize-space(.)='免收' and not(*)]",
            "目标提单保函免收状态", required=False, timeout=0,
        ):
            self.logger.info("[SNLWY][SI_LOI] 保函状态为免收，跳过后续操作")
            return False
        self._find_loi_upload_button(row).click()
        self._wait_loi(self._loi_dialog, "点击上传保函后未出现弹窗")
        return True

    def _wait_loi_search_ready(self: "SnlwySiLoiTask", timeout: float = 60):
        """签单页使用 base-query 查询区；排除缓存页面和禁用按钮。"""
        deadline = time.monotonic() + timeout
        while True:
            self._check_booking_session()
            for button in self.dom._find_eles(
                selectors.LOI_SEARCH_BUTTON, "签单及打印查询按钮", required=False, timeout=0,
            ):
                disabled = {"disabled", "is-disabled", "is-loading"}.intersection(
                    (button.attr("class") or "").split()
                )
                if (button.states.is_displayed and button.states.is_enabled
                        and button.states.is_clickable and not disabled
                        and button.attr("disabled") is None
                        and button.attr("aria-disabled") != "true"):
                    return button
            if time.monotonic() >= deadline:
                raise ElementOperationError("签单及打印页面仍在加载，查询按钮不可点击")
            time.sleep(0.3)

    def _check_loi_response(self: "SnlwySiLoiTask", result) -> None:
        self._check_booking_session(result)
        body = result.get("response") if isinstance(result, dict) else None
        if not isinstance(body, dict) or body.get("code") != 0:
            message = body.get("msg") if isinstance(body, dict) else "响应为空"
            raise BusinessError(f"查询保函提单失败：{message}")

    def _find_loi_upload_button(self: "SnlwySiLoiTask", row: str, timeout: float = 5):
        """先检查行内按钮，再悬浮更多；仅接受目标行关联或本次展开的浮层。"""
        def available(elements):
            return next((e for e in elements if e.states.is_displayed
                         and e.states.is_enabled and e.states.is_clickable), None)

        inline = row + "//*[contains(@class,'action-bar')]//" + selectors.LOI_UPLOAD_ACTION
        button = available(self.dom._find_eles(inline, "上传保函", required=False, timeout=0))
        if button:
            return button
        more_selector = row + (
            "//*[contains(@class,'action-bar')]"
            "//*[translate(normalize-space(),'.…','')='更多' and "
            "not(*[translate(normalize-space(),'.…','')='更多'])]"
            "[not(ancestor-or-self::*[@disabled or @aria-disabled='true' or contains(@class,'disabled')])]"
        )
        more = available(self.dom._find_eles(more_selector, "提单更多", required=False, timeout=0))
        if more:
            previous = {p.attr("id") for p in self.dom._find_eles(
                selectors.BOOKING_ACTION_POPUPS, "提单操作菜单", required=False, timeout=0,
            ) if p.states.is_displayed and p.attr("id")}
            more.hover()
            deadline = time.monotonic() + timeout
            while True:
                ids = set(((more.attr("aria-controls") or "") + " "
                           + (more.attr("aria-describedby") or "")).split())
                button = available(self.dom._find_eles(inline, "上传保函", required=False, timeout=0))
                if button:
                    return button
                for popup in self.dom._find_eles(
                    selectors.BOOKING_ACTION_POPUPS, "提单操作菜单", required=False, timeout=0,
                ):
                    if not popup.states.is_displayed:
                        continue
                    if ids and popup.attr("id") not in ids:
                        continue
                    if not ids and popup.attr("id") in previous:
                        continue
                    button = available(popup.eles("x:.//" + selectors.LOI_UPLOAD_ACTION, timeout=0))
                    if button:
                        return button
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.1)
        raise BusinessError("该单号 无法上传保函 请确认")

    def _loi_type_options(self: "SnlwySiLoiTask"):
        def selectable():
            wrapper = self.dom._find(selectors.LOI_TYPE_SELECT, "保函文件类型", required=False, timeout=0)
            return wrapper and wrapper.states.is_clickable and "is-disabled" not in (wrapper.attr("class") or "").split()

        self._wait_loi(selectable, "保函文件类型仍在加载，无法选择")
        control = self.dom._find(selectors.LOI_TYPE_INPUT, "保函文件类型")
        if control.attr("aria-expanded") != "true":
            self.dom.click(selectors.LOI_TYPE_SELECT, "展开保函文件类型")
        popup_id = control.attr("aria-controls")
        root = f"x://ul[@id={selectors.free_time_xpath_literal(popup_id)}]"
        return self.dom._find_eles(root + "/li", "保函文件类型选项", timeout=30)

    def _select_loi_types(self: "SnlwySiLoiTask", file_types: list[str]) -> None:
        """先检查全部类型是否存在，再补选；保留已选类型和已上传文件。"""
        def option_map():
            return {option.ele("css:.guarantee-upload__type-option-name").text.strip(): option
                    for option in self._loi_type_options()}

        options = option_map()
        missing = [name for name in file_types if name not in options]
        if missing:
            raise BusinessError(f"当前提单没有保函文件类型：{'、'.join(missing)}；可选类型：{'、'.join(options)}")
        for name in file_types:
            option = option_map()[name]
            selected = option.attr("aria-selected") == "true" or "is-selected" in (option.attr("class") or "").split()
            if not selected:
                if "is-disabled" in (option.attr("class") or "").split():
                    raise BusinessError(f"保函文件类型不可选择：{name}")
                option.click()
            self._wait_loi(
                lambda: self.dom._find(selectors.loi_group_selector(name), name, required=False, timeout=0),
                f"选择{name}后未出现上传区域",
            )
        self.dom.click(selectors.LOI_DIALOG_TITLE, "收起保函文件类型")

    def _loi_attachment_count(self: "SnlwySiLoiTask", file_type: str) -> int:
        """只统计对应类型已上传的文件；等待在途上传，避免重试重复添加。"""
        def ready():
            group = self.dom._find(selectors.loi_group_selector(file_type), f"{file_type}上传区域")
            state = group.run_js("""
                const visible = e => e.getClientRects().length > 0 && getComputedStyle(e).display !== 'none';
                const busy = [...this.querySelectorAll('.el-loading-mask, .is-loading, [role=progressbar]')].some(visible);
                const failed = [...this.querySelectorAll('.is-fail, .is-error, .guarantee-upload__error')].filter(visible);
                return {busy, error: failed.map(e => e.innerText).join('；'),
                        count: this.querySelectorAll('.guarantee-upload__file').length};
            """)
            if state["error"]:
                raise FormValidationError(f"{file_type}上传失败：{state['error']}")
            return state if not state["busy"] else None

        return self._wait_loi(ready, f"{file_type}等待文件上传完成超时", timeout=60)["count"]

    def _fill_loi_files(self: "SnlwySiLoiTask", file_type: str, files: list[dict]) -> None:
        expected = len(files)
        current = self._loi_attachment_count(file_type)
        if current > expected:
            raise FormValidationError(f"{file_type}文件数量超出，实际{current}个，期望{expected}个")
        if current == expected:
            self.logger.info(f"[SNLWY][SI_LOI] {file_type}文件数量一致（{current}个），跳过上传")
            return
        # 按类型内下发顺序续传，与 FREE TIME 一致，不比较文件名。
        for index in range(current, expected):
            item = files[index]
            local_path = self._download_cloud_file(item, item["filename"])
            try:
                trigger = selectors.loi_group_selector(file_type) + (
                    "//*[contains(@class,'guarantee-upload__continue-upload')]"
                    "//*[@role='button' and contains(@class,'el-upload')]"
                )
                self.dom._find(trigger, f"{file_type}继续上传").click.to_upload(str(local_path))

                def uploaded():
                    count = self._loi_attachment_count(file_type)
                    if count > index + 1:
                        raise FormValidationError(f"{file_type}文件数量异常，实际{count}个，期望{index + 1}个")
                    return count == index + 1

                self._wait_loi(uploaded, f"{file_type}文件数量校验超时，期望{index + 1}个", timeout=60)
                self.logger.info(f"[SNLWY][SI_LOI] {file_type}已上传{index + 1}/{expected}个文件")
            finally:
                self._cleanup_attachment_download(local_path)
