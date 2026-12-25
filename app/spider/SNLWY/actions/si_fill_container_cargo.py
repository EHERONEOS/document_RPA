"""SNLWY SI 箱货信息填写。"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from DrissionPage._functions.keys import Keys
from DrissionPage.errors import NoRectError

from app.core.task.errors import BusinessError, ElementNotFoundError, ElementOperationError, FormValidationError
from app.spider.SNLWY import selectors

if TYPE_CHECKING:
    from app.spider.SNLWY.tasks.snlwy_si import SnlwySiTask

_CONTENT_PART = "*[contains(@class,'cm-content')]"
_CONTENT_CLEAR = "*[contains(@class,'textarea-clear-icon')]"
_CONTENT_SHELL = "*[contains(@class,'codemirror-shell')]"
_TEXTAREA_PART = "*[contains(@class,'el-textarea__inner')]"
_INPUT_PART = "*[contains(@class,'el-input__inner')]"
_SELECT_INPUT = "input[contains(concat(' ',normalize-space(@class),' '),' el-select__input ')]"
_SELECT_DISPLAY = "div[contains(concat(' ',normalize-space(@class),' '),' el-select ')]"
_DIALOG_SELECT_INPUT = "input[contains(concat(' ',normalize-space(@class),' '),' el-select__input ')]"
_DIALOG_SELECT_DISPLAY = "div[contains(concat(' ',normalize-space(@class),' '),' el-select ')]"
_VALUE_INPUT_MARKERS = ("el-input__inner", "el-textarea__inner")
_CONTAINER_TYPE_LABELS = {"HC": "HC-高箱", "RF": "RF-冷冻"}


def _text(value) -> str:
    return "" if value is None else str(value)


def _is_value_input(part: str) -> bool:
    return any(marker in part for marker in _VALUE_INPUT_MARKERS)


def _as_bool(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    return bool(value)


def _option_visible(option) -> bool:
    style = option.attr("style") or ""
    return "display: none" not in style and "display:none" not in style


def _same_amount(expected: str, actual: str) -> bool:
    """页面重量和体积固定显示 3 位小数，2.2222 会显示成 2.222。"""
    try:
        return round(float(expected), 3) == round(float(actual), 3)
    except ValueError:
        return False


def _hs_option_matches(option_text: str, value: str) -> bool:
    """HS Code 展示可能带说明，编码必须与下发值完全一致。"""
    text = option_text.strip()
    if text == value:
        return True
    head = text.split(" ", 1)[0].split("(", 1)[0]
    return head == value


class SiFillContainerCargoMixin:
    """封装集装箱及货物信息。"""

    def _fill_container_cargo(self: "SnlwySiTask") -> None:
        """兼容原有组合入口；主任务分别展示货物与箱信息步骤。"""
        self._fill_cargo_summary()
        self._fill_containers()

    def _fill_cargo_summary(self: "SnlwySiTask") -> None:
        """按页面顺序逐项填写货物汇总，最后统一校验。"""
        self.dom.scroll_to_see("c:.cargo-content", name="货物信息")

        # 1. 货物描述：唛头和英文品名为富文本，中文品名为普通文本域。
        self._fill_cargo_text("唛头", "totalMarks")
        self._fill_cargo_text("货物描述", "totalGoodsDesc")
        self._fill_cargo_input("中文品名", "totalCnGoodsDesc", part=_TEXTAREA_PART)

        # 2. 商品和包装：HS Code 搜索编码，包装代码由包装名称联动带出。
        self._fill_cargo_select("HS Code", "totalHsCode", hs_code=True)
        self._fill_cargo_select("包装名称", "totalAmountUnitName")

        # 3. 有默认箱时这三项为只读汇总，先清空箱列表让页面恢复输入框。
        self.dom.click(selectors.CNTR_TAB, "箱详情")
        self._delete_all_containers()
        self._fill_cargo_input("箱内件数", "totalAmount")
        self._fill_cargo_input("毛重(KGS)", "totalGrossWeight")
        self._fill_cargo_input("体积(CBM)", "totalVolume")

        # 4. 统一校验，通过后移除已处理字段。
        self._verify_cargo_summary()

    def _fill_cargo_text(
        self: "SnlwySiTask", label: str, key: str,
        *, part: str = _CONTENT_PART,
    ) -> None:
        """内容不同时清空重填，富文本保留原始空白。"""
        self._fill_cargo_field_if_changed(
            selectors.cargo_content_selector(label, part),
            label,
            key,
        )

    def _fill_cargo_input(
        self: "SnlwySiTask", label: str, key: str,
        *, part: str = _INPUT_PART,
    ) -> None:
        """普通输入框和文本域使用 value 比较，并由 input_text 清空。"""
        self._fill_cargo_text(label, key, part=part)

    def _fill_cargo_select(
        self: "SnlwySiTask", label: str, key: str,
        *, options: str = selectors.COUNTRY_OPTIONS, hs_code: bool = False,
    ) -> None:
        """HS Code 按编码精确比对，包装名称相同时触发包装代码联动。"""
        value = _text(self.content.get(key, "")).strip()
        if not value:
            return
        display = self.dom.get_text(
            selectors.cargo_content_selector(label, _SELECT_DISPLAY),
            label,
        )
        if hs_code:
            if not _hs_option_matches(display, value):
                self._select_hs_code(label, value)
            return

        field_selector = selectors.cargo_content_selector(label, _SELECT_INPUT)
        if key == "totalAmountUnitName" and value == display.strip():
            # 初始化可能只有包装名称，重复点击同名选项不会触发 change。
            self.dom.click(field_selector, name=label)
            for option in self.dom._find_eles(options, name=f"{label}选项"):
                option_text = _text(getattr(option, "text", "")).strip()
                if option_text and option_text != value and _option_visible(option):
                    option.click()
                    self.dom.page.run_js(
                        "arguments[0].blur();", self.dom._find(field_selector, label),
                    )
                    break
            else:
                raise ElementNotFoundError(f"{label}没有可切换的其他选项：{value}")
        elif key != "totalAmountUnitName" and value == display.strip():
            return
        self.dom.select_by_word(
            field_selector,
            value,
            options,
            name=label,
        )

    def _select_hs_code(self: "SnlwySiTask", label: str, value: str) -> None:
        """HS Code 需先输入编码过滤，再点编码完全匹配的选项。"""
        field_selector = selectors.cargo_content_selector(label, _SELECT_INPUT)
        self.dom.input_text(field_selector, value, name=label, blur=False)
        time.sleep(1)
        matched = None
        for option in self.dom._find_eles(
            selectors.HS_CODE_OPTIONS, name=f"{label}选项", required=False,
        ):
            if _hs_option_matches(str(getattr(option, "text", "") or ""), value):
                matched = option
                break
        if matched is None:
            raise ElementNotFoundError(f"{label}选项不存在：{value}")
        matched.click()
        self.dom.page.run_js("arguments[0].blur();", self.dom._find(field_selector, label))

    def _fill_cargo_field_if_changed(
        self: "SnlwySiTask",
        field_selector: str,
        label: str,
        content_key: str,
    ) -> None:
        """字段内容与预期不一致时重新填写。

        富文本先悬停并点清除；输入框和文本域由 input_text 清空。
        """
        expected_value = _text(self.content.get(content_key, ""))
        is_value_input = _is_value_input(field_selector)
        current_value = (
            self.dom.get_value(field_selector, label)
            if is_value_input
            else self.dom.get_raw_text(field_selector, label)
        )
        if current_value == expected_value:
            return
        if not is_value_input and current_value and current_value.strip() != "请输入":
            # cm-content 随长文本撑高，悬停其中心可能落在可见编辑框外。
            self.dom._find(selectors.cargo_content_selector(label, _CONTENT_SHELL), label).hover()
            clear_selector = selectors.cargo_content_selector(label, _CONTENT_CLEAR)
            clear_name = f"清除{label}"
            clear_button = self.dom._find(clear_selector, clear_name)
            if not clear_button.wait.clickable(timeout=5, raise_err=False):
                raise ElementOperationError(
                    f"{clear_name}元素不可点击：{clear_selector}；悬停外层编辑框后等待=5s"
                )
            self.dom.click(clear_selector, clear_name)
        self.dom.input_text(field_selector, expected_value, name=label)

    def _verify_cargo_summary(self: "SnlwySiTask") -> None:
        """校验已填货物汇总字段，通过后从 remain_content 删除。"""
        # 1. 货物描述：按填写顺序逐字段校验。
        self._verify_cargo_text("唛头", "totalMarks")
        self._verify_cargo_text("货物描述", "totalGoodsDesc")
        self._verify_cargo_input("中文品名", "totalCnGoodsDesc", part=_TEXTAREA_PART)

        # 2. 商品和包装：包装代码为只读文本，仅校验。
        self._verify_cargo_select("HS Code", "totalHsCode")
        self._verify_cargo_select("包装名称", "totalAmountUnitName")
        self.verify_page_value(
            selector=selectors.cargo_content_text_selector("包装代码"),
            field_path="totalAmountUnit",
            selector_type="text",
            name="包装代码",
            skip_if_empty=True,
        )

        # 3. 数量、重量和体积。
        self._verify_cargo_input("箱内件数", "totalAmount")
        self._verify_cargo_input("毛重(KGS)", "totalGrossWeight")
        self._verify_cargo_input("体积(CBM)", "totalVolume")

    def _verify_cargo_text(
        self: "SnlwySiTask", label: str, key: str,
        *, part: str = _CONTENT_PART, selector_type: str = "raw_text",
    ) -> None:
        """校验文本；未下发字段按原有规则标记完成。"""
        if key not in self.content:
            self.mark_field_done(key)
            return
        self.verify_page_value(
            selector=selectors.cargo_content_selector(label, part),
            field_path=key,
            selector_type=selector_type,
            name=label,
        )

    def _verify_cargo_input(
        self: "SnlwySiTask", label: str, key: str,
        *, part: str = _INPUT_PART,
    ) -> None:
        """普通输入框和文本域按 value 校验。"""
        self._verify_cargo_text(label, key, part=part, selector_type="value")

    def _verify_cargo_select(self: "SnlwySiTask", label: str, key: str) -> None:
        """HS Code 比对完整编码，包装名称比对完整展示文本。"""
        value = _text(self.content.get(key, "")).strip()
        if not value:
            self.mark_field_done(key)
            return
        actual = self.dom.get_text(
            selectors.cargo_content_selector(label, _SELECT_DISPLAY),
            label,
        )
        matches = _hs_option_matches(actual, value) if key == "totalHsCode" else value == actual.strip()
        if not matches:
            raise FormValidationError(f"{label}校验失败，实际值：{actual}，期望值：{value}")
        self.mark_field_done(key)

    def _fill_containers(self: "SnlwySiTask") -> None:
        """先清空官网默认箱，再按下发数据逐箱添加并统一校验。"""
        containers = self.content.get("containers") or []
        if not containers:
            raise BusinessError("后台下发的集装箱信息为空")
        if any(_as_bool(container.get("isOog")) for container in containers):
            raise BusinessError("添加OOG功能需要调试 请联系RPA人员")
        self.dom.click(selectors.CNTR_TAB, "箱详情")
        self._delete_all_containers()

        self.dom.scroll_to_see(selectors.ADD_CONTAINER_BTN, name="添加箱")
        self.dom.click(selectors.ADD_CONTAINER_BTN, name="添加箱")
        self.dom._find(selectors.CONTAINER_DIALOG, "添加箱信息")
        for index, container in enumerate(containers):
            if index:
                self.dom.click(selectors.DIALOG_ADD_CONTAINER_BTN, name=f"添加第{index + 1}个箱")
                time.sleep(0.5)
            with self._step(f"集装箱 第{index + 1}箱 {container.get('containerNo', '')} 填写"):
                self._fill_one_container(container, index)
        self._confirm_container_dialog()
        self._verify_container_rows(containers)

    def _delete_all_containers(self: "SnlwySiTask") -> None:
        """每次删除当前第一行，等待行数减少，避免节点失效或漏删。"""
        remaining = len(self.dom._find_eles(
            selectors.CONTAINER_ROWS, "箱信息列表", required=False, timeout=1,
        ) or [])
        while remaining:
            self.dom.scroll_to_see(selectors.DELETE_FIRST_CONTAINER_BTN, name="删除默认箱")
            self.dom.click(selectors.DELETE_FIRST_CONTAINER_BTN, name="删除默认箱")
            for _ in range(10):
                current = len(self.dom._find_eles(
                    selectors.CONTAINER_ROWS, "删除后的箱信息列表", required=False, timeout=0.5,
                ) or [])
                if current < remaining:
                    remaining = current
                    break
                time.sleep(0.3)
            else:
                raise FormValidationError(f"删除默认箱失败，官网仍有 {current} 个箱，停止添加")

    def _confirm_container_dialog(self: "SnlwySiTask") -> None:
        """确认添加并等待弹窗关闭。"""
        self._click_in_dialog(selectors.DIALOG_CONFIRM_BTN, "确定")
        self._continue_if_container_type_mismatch()
        for _ in range(10):
            if not self._container_dialog_visible():
                break
            time.sleep(0.3)
        else:
            raise FormValidationError("确定添加后箱信息弹窗未关闭")

    def _container_dialog_visible(self: "SnlwySiTask") -> bool:
        """关闭后弹窗节点可能还在，真正隐藏的是外层遮罩。"""
        dialog = self.dom._find(
            selectors.CONTAINER_DIALOG,
            "添加箱信息",
            required=False,
            timeout=0.5,
        )
        if not dialog:
            return False
        return bool(dialog.run_js(
            "const overlay = this.closest('.el-overlay') || this;"
            "const style = getComputedStyle(overlay);"
            "return style.display !== 'none'"
            " && style.visibility !== 'hidden'"
            " && overlay.getClientRects().length > 0;"
        ))

    def _continue_if_container_type_mismatch(self: "SnlwySiTask") -> None:
        """尺寸箱型与系统不一致时，保留录入值并点继续。没有弹窗则跳过。"""
        continue_btn = self.dom._find(
            selectors.CONTAINER_TYPE_MISMATCH_CONTINUE,
            "尺寸箱型不符继续",
            required=False,
            timeout=2,
        )
        if continue_btn:
            self.dom.click(selectors.CONTAINER_TYPE_MISMATCH_CONTINUE, "继续")

    def _fill_one_container(self: "SnlwySiTask", container: dict, index: int) -> None:
        """按弹窗顺序填写单箱信息，启用 VGM 后继续填写称重信息。"""
        name = f"第{index + 1}个箱"

        # 必填星号由 CSS 渲染。输入箱号后选择同名选项。
        self._fill_dialog_select(container, name, "箱号", "containerNo", search=True)
        self._verify_container_autofill(container, name)
        self._fill_dialog_select(container, name, "箱经营人", "soc")

        # 2. 铅封号、件数、重量和体积。
        self._fill_dialog_input(container, name, "铅封号", "sealNo")
        self._fill_dialog_input(container, name, "件数", "packages")
        self._fill_dialog_input(container, name, "毛重(KGS)", "grossWeight")
        self._fill_dialog_input(container, name, "体积(CBM)", "volume")

        # 3. VGM：先确认称重区域已展开，再填写称重方法、时间、重量和签名。
        if not _as_bool(container.get("isVgm")):
            return
        # 选择箱号可能自动带出并展开 VGM，此时页面没有“添加 VGM”按钮。
        # 折叠字段可能仍在 DOM 中，用原生布局检查避免 is_displayed 抛 NoRectError。
        vgm_field = self.dom._find(
            selectors.container_dialog_selector("VGM箱总重", _INPUT_PART),
            f"{name}VGM箱总重",
            required=False,
            timeout=1,
        )
        vgm_visible = bool(vgm_field and vgm_field.run_js(
            "const style = getComputedStyle(this);"
            "return style.display !== 'none'"
            " && style.visibility !== 'hidden'"
            " && this.getClientRects().length > 0;"
        ))
        if not vgm_visible:
            self._click_in_dialog(selectors.DIALOG_VGM_BTN, f"{name}添加 VGM")
            time.sleep(0.5)
        self._fill_dialog_select(container, name, "称重方法", "method")
        self._fill_dialog_input(container, name, "称重时间", "weightingDate", date=True)
        self._fill_dialog_input(container, name, "VGM箱总重", "weight")
        self._fill_dialog_input(container, name, "称重地点", "weightingPlace")
        self._fill_dialog_input(container, name, "签名验证", "signature")

    def _verify_container_autofill(self: "SnlwySiTask", container: dict, name: str) -> None:
        """选择箱号后校验官网回填值，禁止用下发值覆盖尺寸和箱型。"""
        container_no = _text(container.get("containerNo")).strip()
        for _ in range(10):
            size = self.dom.get_text(
                selectors.container_dialog_selector("尺寸", _DIALOG_SELECT_DISPLAY), f"{name}尺寸",
            ).strip()
            kind = self.dom.get_text(
                selectors.container_dialog_selector("箱型", _DIALOG_SELECT_DISPLAY), f"{name}箱型",
            ).strip()
            if size and kind and "请选择" not in size and "请选择" not in kind:
                break
            time.sleep(0.3)
        else:
            raise FormValidationError(f"箱号{container_no} 官网尺寸或箱型未回填，停止添加")

        expected_size = _text(container.get("containerSize")).strip()
        expected_kind = _text(container.get("splitContainerType")).strip()
        # 官网可能只展示 HC，下发值可能附带中文说明（HC-高箱）。
        actual_code = kind.split("-", 1)[0].strip()
        expected_code = expected_kind.split("-", 1)[0].strip()
        if size != expected_size or actual_code != expected_code:
            # 仅代码展示时补充已知说明；完整名称及未知箱型保留原文。
            kind_label = _CONTAINER_TYPE_LABELS.get(kind, kind)
            raise FormValidationError(
                f"箱号{container_no} 箱型尺寸 与官网不一致 "
                f"官网为{size}*{kind_label} 下发值为{expected_size}*{expected_kind}"
            )

    def _fill_dialog_input(
        self: "SnlwySiTask", container: dict, name: str, label: str, key: str,
        *, date: bool = False,
    ) -> None:
        """仅填写非空值；日期输入后回车确认。"""
        value = _text(container.get(key, "")).strip()
        if not value:
            return
        field_name = f"{name}{label}"
        selector = selectors.container_dialog_selector(label, _INPUT_PART)
        self._scroll_dialog_field(selector, field_name)
        if date:
            self.dom.input_text(selector, value, name=field_name, blur=False)
            self.dom._find(selector, field_name).input(Keys.ENTER)
            return
        self.dom.input_text(selector, value, name=field_name)

    def _fill_dialog_select(
        self: "SnlwySiTask", container: dict, name: str, label: str, key: str,
        *, search: bool = False,
    ) -> None:
        """仅选择非空值；搜索型下拉优先点击完全匹配的选项。"""
        value = _text(container.get(key, "")).strip()
        if not value:
            return
        field_name = f"{name}{label}"
        display_selector = selectors.container_dialog_selector(label, _DIALOG_SELECT_DISPLAY)
        field_selector = (
            selectors.container_dialog_selector(label, _DIALOG_SELECT_INPUT) if search else display_selector
        )
        self._scroll_dialog_field(field_selector, field_name)
        display = self.dom.get_text(display_selector, field_name).strip()
        if value == display and display != "请选择":
            return
        if not search:
            self.dom.select_by_word(
                field_selector,
                value,
                selectors.ELEMENT_SELECT_OPTIONS,
                name=field_name,
            )
            return
        self.dom.input_text(field_selector, value, name=field_name, blur=False)
        time.sleep(1)
        if self._click_exact_option(value):
            self.dom.page.run_js("arguments[0].blur();", self.dom._find(field_selector, field_name))
            return
        self.dom._find(field_selector, field_name).input(Keys.ENTER)
        actual = self.dom.get_text(display_selector, field_name).strip()
        if actual != value:
            raise FormValidationError(f"{field_name}校验失败，实际值：{actual}，期望值：{value}")

    def _click_exact_option(self: "SnlwySiTask", value: str) -> bool:
        for option in self.dom._find_eles(
            selectors.ELEMENT_SELECT_OPTIONS,
            name="下拉选项",
            required=False,
            timeout=5,
        ) or []:
            text = str(getattr(option, "text", "") or "").strip()
            if text == value and _option_visible(option):
                option.click()
                return True
        return False

    def _scroll_dialog_field(self: "SnlwySiTask", selector: str, name: str) -> None:
        """弹窗内部滚动，避免折叠或视口外元素没有位置。"""
        element = self.dom._find(selector, name)
        element.run_js("this.scrollIntoView({block:'center', inline:'nearest'})")

    def _click_in_dialog(self: "SnlwySiTask", selector: str, name: str) -> None:
        element = self.dom._find(selector, name)
        element.run_js("this.scrollIntoView({block:'center', inline:'nearest'})")
        time.sleep(0.2)
        try:
            self.dom.click(selector, name)
        except NoRectError:
            element.click(by_js=True)

    def _container_row_exists(self: "SnlwySiTask", container_no: str) -> bool:
        if not container_no:
            return False
        return bool(self.dom._find(
            selectors.container_row_selector(container_no),
            container_no,
            required=False,
            timeout=1,
        ))

    def _verify_container_rows(self: "SnlwySiTask", containers: list[dict]) -> None:
        """按页面实际展示校验箱详情和 VGM，通过后删除剩余字段。"""
        self.dom.click(selectors.CNTR_TAB, "箱详情")
        mismatch = self.dom._find(
            selectors.CONTAINER_BOOKING_MISMATCH,
            "实装箱汇总与订舱单不匹配提示",
            required=False,
            timeout=2,
        )
        if mismatch and mismatch.states.is_displayed:
            raise FormValidationError(f"实装箱汇总：{mismatch.text.strip()}")

        for index, container in enumerate(containers):
            with self._step(f"集装箱 第{index + 1}箱 {container.get('containerNo', '')} 校验"):
                self._verify_cntr_tab_row(container, index)
        if any(_as_bool(container.get("isVgm")) for container in containers):
            self.dom.click(selectors.VGM_TAB, "VGM")
            time.sleep(0.5)
            for index, container in enumerate(containers):
                if _as_bool(container.get("isVgm")):
                    with self._step(f"VGM 第{index + 1}箱 {container.get('containerNo', '')} 校验"):
                        self._verify_vgm_tab_row(container, index)
            self.dom.click(selectors.CNTR_TAB, "箱详情")
        self._mark_containers_done(containers)

    def _container_row_cells(self: "SnlwySiTask", container_no: str, name: str) -> dict[str, str]:
        headers = self.dom._find_eles(
            "x://*[contains(@class,'cntr-card')]"
            "//*[contains(@class,'el-table__header-wrapper')][1]//th",
            "箱信息表头",
        )
        row = self.dom._find(selectors.container_row_selector(container_no), name, timeout=5)
        names = [str(getattr(header, "text", "") or "").strip() for header in headers]
        values = [str(getattr(cell, "text", "") or "").strip() for cell in row.eles("css:td")]
        return dict(zip(names, values))

    def _verify_cntr_tab_row(self: "SnlwySiTask", container: dict, index: int) -> None:
        """箱详情列：箱号和铅封号同格，尺寸箱型拼成 20RH，体积保留 3 位小数。"""
        name = f"第{index + 1}个箱"
        container_no = _text(container.get("containerNo")).strip()
        if not container_no:
            raise FormValidationError(f"{name}缺少箱号")
        cells = self._container_row_cells(container_no, name)
        number_cell = self._require_container_cell(cells, "箱号/铅封号", name)
        actual_number, _, actual_seal = number_cell.partition("\n")
        if container_no != actual_number.strip():
            raise FormValidationError(f"{name}箱号校验失败，实际值：{number_cell}，期望值：{container_no}")
        seal_no = _text(container.get("sealNo")).strip()
        if seal_no and seal_no != actual_seal.strip():
            raise FormValidationError(f"{name}铅封号校验失败，实际值：{number_cell}，期望值：{seal_no}")

        type_value = _text(container.get("splitContainerType")).strip()
        type_code = type_value.split("-", 1)[0].strip()
        size = _text(container.get("containerSize")).strip()
        expected_type = f"{size}{type_code}"
        actual_type = "".join(self._require_container_cell(cells, "尺寸箱型", name).split())
        if expected_type and expected_type != actual_type:
            raise FormValidationError(
                f"{name}尺寸箱型校验失败，实际值：{actual_type}，期望值：{expected_type}"
            )
        self._require_same_cell(cells, "箱经营人", _text(container.get("soc")), name, numeric=False)
        self._require_same_cell(cells, "箱状态", _text(container.get("containerStatus")), name, numeric=False)
        self._require_same_cell(cells, "箱内件数", _text(container.get("packages")), name)
        self._require_same_cell(cells, "毛重(KGS)", _text(container.get("grossWeight")), name)
        self._require_same_cell(cells, "体积(CBM)", _text(container.get("volume")), name)

    def _verify_vgm_tab_row(self: "SnlwySiTask", container: dict, index: int) -> None:
        """VGM 列：箱总重显示为 3 位小数，时间和签名按原文比对。"""
        name = f"第{index + 1}个箱"
        container_no = _text(container.get("containerNo")).strip()
        cells = self._container_row_cells(container_no, name)
        self._require_same_cell(cells, "VGM箱重(KGS)", _text(container.get("weight")), name)
        self._require_same_cell(cells, "称重方法", _text(container.get("method")), name, numeric=False)
        self._require_same_cell(cells, "VGM称重时间", _text(container.get("weightingDate")), name, numeric=False)
        self._require_same_cell(cells, "VGM称重地点", _text(container.get("weightingPlace")), name, numeric=False)
        self._require_same_cell(cells, "VGM签名验证", _text(container.get("signature")), name, numeric=False)

    def _require_container_cell(self: "SnlwySiTask", cells: dict, header: str, name: str) -> str:
        if header not in cells:
            raise FormValidationError(f"{name}缺少列：{header}，实际列：{list(cells)}")
        return cells[header]

    def _require_same_cell(
        self: "SnlwySiTask",
        cells: dict,
        header: str,
        expected: str,
        name: str,
        *,
        numeric: bool = True,
    ) -> None:
        expected = expected.strip()
        if not expected:
            return
        actual = self._require_container_cell(cells, header, name)
        matched = actual == expected or (numeric and _same_amount(expected, actual))
        if not matched:
            raise FormValidationError(f"{name}{header}校验失败，实际值：{actual}，期望值：{expected}")

    def _mark_containers_done(self: "SnlwySiTask", containers: list[dict]) -> None:
        """箱详情和 VGM 校验通过后，按原有规则移除已处理字段。"""
        keys = (
            "containerNo", "soc", "containerSize", "splitContainerType",
            "sealNo", "packages", "grossWeight", "volume",
            "method", "weightingDate", "weight", "weightingPlace", "signature",
            "isVgm", "containerStatus", "isOog",
        )
        for index in range(len(containers)):
            for key in keys:
                self.mark_field_done(["containers", index, key])
