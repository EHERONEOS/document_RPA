"""SNLWY FREE TIME 填单；仅添加到待提交区，不点击整页提交。"""

from __future__ import annotations

import time
from pathlib import Path
from typing import TYPE_CHECKING

from DrissionPage.errors import CanNotClickError, ElementLostError, NoRectError

from app.core.task.errors import BusinessError, FormValidationError
from app.spider.SNLWY import selectors

if TYPE_CHECKING:
    from app.spider.SNLWY.tasks.snlwy_si_freetime import SnlwySiFreeTimeTask


def _text(value) -> str:
    return "" if value is None else str(value).strip()


class SiFreeTimeApplyMixin:
    """查询、匹配、添加和填写 FREE TIME 申请。"""

    def _free_time_apply(self: "SnlwySiFreeTimeTask") -> None:
        """同港口连续处理时只查询一次；每条核验完成后才标记已填写。"""
        bl_no, items = self._validate_free_time_input()
        if items:
            self._open_free_time_page()
            previous_port = None
            for index, item in enumerate(items):
                port = _text(item["portCode"])
                with self._step(f"FREE TIME 第{index + 1}条 {port} {item['containerType']} {item['applicationProject']}"):
                    if port != previous_port:
                        self._query_free_time(bl_no, port)
                        previous_port = port
                    self._fill_free_time_item(bl_no, item)
                    self.mark_field_done(["freeTimeContainers", index])
        self.mark_field_done("freeTimeContainers")
        self.mark_field_done("freeTimeApplication")

    def _validate_free_time_input(self: "SnlwySiFreeTimeTask") -> tuple[str, list]:
        """先验证完整下发，避免中途发现无效数据或同一申请互相覆盖。"""
        bl_no = self.content.get("blNo")
        items = self.content.get("freeTimeContainers")
        if not isinstance(items, list):
            raise BusinessError("freeTimeContainers必须是列表")
        if items and (not isinstance(bl_no, str) or not bl_no.strip()):
            raise BusinessError("FREE TIME缺少提单号blNo")
        seen = {}
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                raise BusinessError(f"第{index + 1}条FREE TIME必须是对象")
            for key in ("portCode", "containerType", "applicationProject", "reasonsForApplyingForExemption"):
                if not isinstance(item.get(key), str) or not item[key].strip():
                    raise BusinessError(f"第{index + 1}条FREE TIME缺少{key}")
            days = _text(item.get("daysOfExemption"))
            if not days.isascii() or not days.isdecimal() or not 1 <= int(days) <= 9999:
                raise BusinessError(f"第{index + 1}条FREE TIME申请天数必须为1至9999的整数")
            files = item.get("attachments", [])
            if not isinstance(files, list):
                raise BusinessError(f"第{index + 1}条FREE TIME的attachments必须是列表")
            filenames = set()
            for attachment in files:
                if not isinstance(attachment, dict) or not _text(attachment.get("filename")) or not _text(attachment.get("objectName")):
                    raise BusinessError(f"第{index + 1}条FREE TIME附件缺少filename或objectName")
                filename = attachment["filename"]
                if not isinstance(filename, str) or Path(filename).name != filename or "\\" in filename or filename in {".", ".."}:
                    raise BusinessError("FREE TIME附件filename必须是文件名")
                if filename in filenames:
                    raise BusinessError(f"FREE TIME附件文件名重复：{filename}")
                filenames.add(filename)
            key = tuple(_text(item[name]) for name in ("portCode", "containerType", "applicationProject"))
            if key in seen and seen[key] != item:
                raise BusinessError(f"FREE TIME重复申请的数据不一致：{key}")
            seen[key] = item
        return _text(bl_no), items

    def _open_free_time_page(self: "SnlwySiFreeTimeTask") -> None:
        """已在申请页时不刷新，保留待提交区以支持失败后重试。"""
        if str(self.page.url).split("?", 1)[0] != selectors.FREE_TIME_URL:
            self.page.get(selectors.FREE_TIME_URL)
            self._free_time_port_options = {}
        self.dom._find(selectors.FREE_TIME_QUERY, "FREE TIME查询条件", timeout=30)
        mode = self.dom.get_text(selectors.FREE_TIME_MODE, "查询方式").strip()
        if mode != "提单号":
            self.dom.select_by_word(selectors.FREE_TIME_MODE, "提单号", selectors.ELEMENT_SELECT_OPTIONS, name="查询方式")

    def _free_time_options(self: "SnlwySiFreeTimeTask", selector: str) -> list:
        """根据控件的aria-controls限定选项，等待异步港口查询完成。"""
        control = self.dom._find(selector, "FREE TIME下拉框")
        field = control.ele("css:input[role=combobox]")
        if field.attr("aria-expanded") != "true":
            self.dom.click(selector, "展开FREE TIME下拉框")
        popup_id = field.attr("aria-controls")
        option_selector = f"x://*[@id={selectors.free_time_xpath_literal(popup_id)}]/li"
        return self.dom._find_eles(option_selector, "FREE TIME下拉选项", timeout=30)

    def _query_free_time(self: "SnlwySiFreeTimeTask", bl_no: str, port: str) -> None:
        self.dom.input_text(selectors.FREE_TIME_BL, bl_no, "FREE TIME提单号")
        self._check_free_time_bl_notice()
        selected = selectors.FREE_TIME_PORT + "//*[contains(@class,'el-select__placeholder')]"
        if self.dom.get_text(selected, "当前港口").strip() != port:
            options = self._free_time_options(selectors.FREE_TIME_PORT)
            # 官网查询后可能把TOKYO/SHANGHAI改显示为JPTYO/CNSHA；保留本页
            # 首次实际出现的名称与选项ID对应关系，换港时仍能使用下发名称。
            aliases = getattr(self, "_free_time_port_options", {})
            for option in options:
                aliases[option.text.strip()] = option.attr("id")
            self._free_time_port_options = aliases
            option = next((option for option in options
                           if option.text.strip() == port or option.attr("id") == aliases.get(port)), None)
            if option is None:
                raise BusinessError(f"提单{bl_no}没有港口选项：{port}")
            option.click()
        # 不对Import/Export显示名做猜测，查询时选中当前港口的所有类型。
        for option in self._free_time_options(selectors.FREE_TIME_TYPES):
            if "is-disabled" in (option.attr("class") or ""):
                continue
            if option.attr("aria-selected") != "true" and "is-selected" not in (option.attr("class") or ""):
                option.click()
        self.dom.click(selectors.FREE_TIME_QUERY + "//*[contains(@class,'query-label')]", "收起申请类型")
        button = self.dom._find(selectors.FREE_TIME_SEARCH, "查询FREE TIME")
        # 监听本次查询的禁用→恢复过程，防止下一港口复用上一次的非空表格。
        button.run_js("""
            this.dataset.rpaQueryStarted = '';
            this._rpaQueryObserver = new MutationObserver(records => {
                if (this.disabled || records.some(r => r.oldValue === 'true')) {
                    this.dataset.rpaQueryStarted = '1';
                }
            });
            this._rpaQueryObserver.observe(this, {
                attributes: true, attributeFilter: ['disabled', 'aria-disabled'], attributeOldValue: true
            });
        """)
        try:
            self.dom.click(selectors.FREE_TIME_SEARCH, "查询FREE TIME")
            self._wait_free_time(
                lambda: button.run_js("return this.dataset.rpaQueryStarted === '1' && !this.disabled && this.getAttribute('aria-disabled') !== 'true';"),
                f"提单{bl_no}港口{port}等待查询完成超时",
            )
        finally:
            button.run_js("this._rpaQueryObserver.disconnect(); delete this._rpaQueryObserver; delete this.dataset.rpaQueryStarted;")
        rows = self.dom._find_eles(selectors.FREE_TIME_RESULTS + "//*[@data-row-id]", "查询结果", required=False, timeout=1)
        if not rows:
            raise BusinessError(f"提单{bl_no}港口{port}无可申请记录")
        # portCode可能是TOKYO，官网行ID使用JPTYO，以本次已完成查询的代码为准。
        self._free_time_result_port = rows[0].attr("data-row-id").split("|", 1)[0]

    def _check_free_time_bl_notice(self: "SnlwySiFreeTimeTask", timeout: float = 5) -> None:
        """输入提单号后监测5秒，遇到可见警告或错误提示立即返回官网原文。"""
        deadline = time.monotonic() + timeout
        while True:
            for notice in self.dom._find_eles(
                selectors.FREE_TIME_BL_NOTICES, "FREE TIME提单号提示", required=False, timeout=0,
            ):
                message = notice.run_js(
                    "return this.getClientRects().length > 0"
                    " && getComputedStyle(this).visibility !== 'hidden'"
                    " ? (this.innerText || this.textContent || '').trim() : '';"
                )
                if message:
                    raise BusinessError(f"FREE TIME官网提示：{message}")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(0.1, remaining))

    def _wait_free_time(self: "SnlwySiFreeTimeTask", predicate, message: str, timeout: float = 30):
        deadline = time.monotonic() + timeout
        while True:
            result = predicate()
            if result:
                return result
            if time.monotonic() >= deadline:
                raise FormValidationError(message)
            time.sleep(0.2)

    def _free_time_rows(self: "SnlwySiFreeTimeTask", *, draft: bool = False):
        """逐屏遍历虚拟表格；调用方在yield后立即读取或操作，避免持有过期节点。"""
        root = selectors.FREE_TIME_DRAFT_GRID if draft else selectors.FREE_TIME_RESULTS
        grid = self.dom._find(root, "FREE TIME表格", required=False, timeout=0)
        if not grid:
            return
        scroll = grid.ele("css:.cmg-grid__vscroll")
        scroll.run_js("this.scrollTop = 0;")
        visited = set()
        while True:
            time.sleep(0.1)
            for row in grid.eles("css:[data-row-id]"):
                row_id = row.attr("data-row-id")
                if row_id not in visited:
                    visited.add(row_id)
                    yield row
            if not scroll.run_js("const old = this.scrollTop; this.scrollTop += Math.max(this.clientHeight, 100); return this.scrollTop > old;"):
                break

    def _free_time_matching_ids(self: "SnlwySiFreeTimeTask", bl_no: str, item: dict) -> list[str]:
        """行ID包含港口、类型、提单、船航次、尺寸及箱型，逐项精确匹配。"""
        matched = set()
        for row in self._free_time_rows():
            row_id = row.attr("data-row-id") or ""
            parts = row_id.split("|")
            if (len(parts) >= 7 and parts[0] == self._free_time_result_port
                    and parts[2] == bl_no and parts[1] == item["applicationProject"].strip()
                    and parts[5] + parts[6] == item["containerType"].strip()):
                self._ensure_free_time_pending(row, row_id)
                matched.add(row_id)
        return sorted(matched)

    def _ensure_free_time_pending(self: "SnlwySiFreeTimeTask", row, row_id: str) -> None:
        """查询表第6个数据列为申请状态；未读取到状态也不能继续申请。"""
        cell = row.ele("x:.//*[@role='gridcell' and @aria-colindex='6']", timeout=0)
        status = _text(cell.text) if cell else ""
        if status != "待申请":
            raise BusinessError(
                f"FREE TIME申请状态必须为待申请，实际状态：{status or '未读取到状态'}；记录：{row_id}"
            )

    def _free_time_draft_row(self: "SnlwySiFreeTimeTask", row_id: str):
        toggle = self.dom._find(selectors.FREE_TIME_DRAFT + "//button[contains(@class,'drawer-toggle')]", "展开待提交申请", required=False, timeout=0)
        if toggle and toggle.attr("aria-expanded") == "false":
            toggle.click()
        for row in self._free_time_rows(draft=True):
            if row.attr("data-row-id") == row_id:
                return selectors.free_time_row_selector(row_id, draft=True)
        return None

    def _fill_free_time_item(self: "SnlwySiFreeTimeTask", bl_no: str, item: dict) -> None:
        ids = self._free_time_matching_ids(bl_no, item)
        if not ids:
            raise BusinessError(f"未找到FREE TIME：{bl_no} {item['portCode']} {item['containerType']} {item['applicationProject']}")
        if len(ids) != 1:
            raise BusinessError(f"FREE TIME匹配到多条船航次记录，无法唯一确定申请：{ids}")
        row = self._free_time_draft_row(ids[0])
        if row is None:
            row = self._add_free_time_row(ids[0])
        else:
            self.logger.info(f"[SNLWY][FREE TIME] 复用已添加申请：{ids[0]}")
        self._fill_free_time_row(row, item)

    def _find_free_time_checkbox(self: "SnlwySiFreeTimeTask", row_id: str):
        selector = selectors.free_time_row_selector(row_id) + "//*[contains(@class,'el-checkbox__input')]"
        return self.dom._find(selector, "FREE TIME行复选框", required=False, timeout=0)

    def _set_free_time_selection(self: "SnlwySiFreeTimeTask", row_id: str, checkbox, *, checked: bool) -> None:
        attempts = 0

        def selection_confirmed():
            nonlocal checkbox, attempts
            try:
                current = checkbox or self._find_free_time_checkbox(row_id)
                checkbox = None
                if not current:
                    return False
                classes = (current.attr("class") or "").split()
                if "is-disabled" in classes:
                    return False
                if ("is-checked" in classes) == checked:
                    return True
                if attempts < 3:
                    attempts += 1
                    current.click(by_js=attempts > 1)
            except (CanNotClickError, ElementLostError, NoRectError):
                # 浏览器重绘后旧节点可能已失效，下一轮按行 ID 重新定位。
                pass
            return False

        action = "勾选" if checked else "取消勾选"
        self._wait_free_time(selection_confirmed, f"FREE TIME{action}未生效：{row_id}", timeout=5)

    def _add_free_time_row(self: "SnlwySiFreeTimeTask", row_id: str) -> str:
        """先清除其他选项，再确认目标行选中、按钮可用后添加。"""
        for row in self._free_time_rows():
            current_id = row.attr("data-row-id")
            if current_id == row_id:
                continue
            checkbox = row.ele("css:.el-checkbox__input", timeout=0)
            if checkbox:
                classes = (checkbox.attr("class") or "").split()
                if "is-checked" in classes and "is-disabled" not in classes:
                    self._set_free_time_selection(current_id, checkbox, checked=False)

        # 清除其他选项后，重新遍历虚拟表格以把目标行滚回渲染范围。
        for row in self._free_time_rows():
            if row.attr("data-row-id") == row_id:
                self._ensure_free_time_pending(row, row_id)
                checkbox = row.ele("css:.el-checkbox__input", timeout=0)
                if not checkbox or "is-disabled" in (checkbox.attr("class") or "").split():
                    raise BusinessError(f"FREE TIME目标行不可申请：{row_id}")
                self._set_free_time_selection(row_id, checkbox, checked=True)
                break
        else:
            raise BusinessError(f"FREE TIME目标行不可申请：{row_id}")

        def add_when_ready():
            try:
                checkbox = self._find_free_time_checkbox(row_id)
                classes = (checkbox.attr("class") or "").split() if checkbox else ()
            except ElementLostError:
                return False
            if "is-checked" not in classes or "is-disabled" in classes:
                return False
            return self.dom.click(selectors.FREE_TIME_ADD, "添加FREE TIME申请", required=False, timeout=0)

        self._wait_free_time(add_when_ready, f"FREE TIME目标行选中后无法添加申请：{row_id}", timeout=5)
        return self._wait_free_time(lambda: self._free_time_draft_row(row_id), "添加FREE TIME申请后未出现对应待提交行")

    def _fill_free_time_row(self: "SnlwySiFreeTimeTask", row: str, item: dict) -> None:
        """输入框由input_text比较旧值；下拉框只在不同时选择，并回读校验。"""
        for column, key, label in ((4, "daysOfExemption", "申请天数"), (7, "remarks", "备注")):
            selector = selectors.free_time_cell_selector(row, column, "input")
            expected = str(int(item[key])) if column == 4 else str(item.get(key) or "")
            self.dom.input_text(selector, expected, f"FREE TIME{label}")
            if self.dom.get_value(selector, label) != expected:
                raise FormValidationError(f"FREE TIME{label}校验失败，期望值：{expected}")
        reason = item["reasonsForApplyingForExemption"].strip()
        selector = selectors.free_time_cell_selector(row, 5, "div[contains(@class,'el-select')][not(contains(@class,'el-select__'))]")
        if self.dom.get_text(selector, "申请理由").strip() != reason:
            self.dom.select_by_word(selector, reason, selectors.ELEMENT_SELECT_OPTIONS, name="FREE TIME申请理由")
        if self.dom.get_text(selector, "申请理由").strip() != reason:
            raise FormValidationError(f"FREE TIME申请理由校验失败，期望值：{reason}")
        self._fill_free_time_attachments(row, item.get("attachments", []))

    def _free_time_attachment_state(self: "SnlwySiFreeTimeTask", row: str) -> dict:
        """仅读取当前行的附件数量和上传状态，不展开浮层或核对文件名。"""
        upload = self.dom._find(row + "//*[contains(@class,'cmc-table-upload')]", "FREE TIME附件")
        return upload.run_js(
            "const visible = e => e.getClientRects().length > 0;"
            "const busy = Array.from(this.querySelectorAll('[aria-busy=true], [role=progressbar], .is-loading, .is-uploading, .is-ready')).some(visible);"
            "const failed = Array.from(this.querySelectorAll('.is-fail, .is-error')).some(visible);"
            "const badge = this.querySelector('.cmc-table-upload__tag');"
            "const match = badge && badge.textContent.match(/([0-9]+)\\s*个附件/);"
            "return {busy, failed, count: match ? Number(match[1]) : 0};"
        )

    def _free_time_attachment_count(self: "SnlwySiFreeTimeTask", row: str) -> int:
        """重试时先等待原上传结束，再用数量判断是否需要继续上传。"""
        def ready():
            state = self._free_time_attachment_state(row)
            if state["failed"]:
                raise FormValidationError("FREE TIME附件显示上传失败，请处理失败项后重试")
            return state if not state["busy"] else None

        state = self._wait_free_time(ready, "等待FREE TIME已有附件上传完成超时", timeout=60)
        return state["count"]

    def _fill_free_time_attachments(self: "SnlwySiFreeTimeTask", row: str, files: list) -> None:
        """数量一致直接跳过；不足时按下发顺序续传剩余项，超出则停止。"""
        expected = len(files)
        current = self._free_time_attachment_count(row)
        if current > expected:
            raise FormValidationError(f"FREE TIME附件数量超出，实际{current}个，期望{expected}个")
        if current == expected:
            self.logger.info(f"[SNLWY][FREE TIME] 附件数量一致（{current}个），跳过上传")
            return
        # 已上传项对应下发列表前current项，保留原顺序即可从失败位置续传。
        for index in range(current, expected):
            item = files[index]
            local_path = self._download_cloud_file(item, item["filename"])
            try:
                trigger = row + "//*[contains(@class,'el-upload') and @role='button']"
                self.dom._find(trigger, "FREE TIME上传附件").click.to_upload(str(local_path))

                def uploaded():
                    count = self._free_time_attachment_count(row)
                    if count > index + 1:
                        raise FormValidationError(f"FREE TIME附件数量异常，实际{count}个，期望{index + 1}个")
                    return count == index + 1

                self._wait_free_time(uploaded, f"FREE TIME附件数量校验超时，期望{index + 1}个", timeout=60)
            finally:
                self._cleanup_attachment_download(local_path)
