"""MSCGW SI 箱货信息填写。"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from app.core.logging.logger import log
from app.core.task.errors import BusinessError, FormValidationError
from app.spider.MSCGW import selectors

if TYPE_CHECKING:
    from app.spider.MSCGW.tasks.mscgw_si import MscgwSiTask


class _ContainerNumberMismatch(Exception):
    """中止本轮接口监听，重新输入箱号。"""


class SiFillContainerCargoMixin:
    """封装集装箱及货物信息。"""

    def _fill_container_cargo(self: "MscgwSiTask") -> None:
        containers = self.content.get("containers", [])
        if not containers:
            raise BusinessError("后台下发的集装箱信息为空")
        self.dom.scroll_to_see("c:#Containers", name="定位到集装箱列表")

        if not self.splitOrConsolidatedBill:
            container_ele = self.dom._find_eles(selectors.CONTAINER_ITEM)
            page_container_count = len(container_ele)
            expected_container_count = len(containers)
            if (
                self.content.get("isDeleteExtraContainer", False)
                and expected_container_count < page_container_count
            ):
                for panel_index in range(page_container_count, expected_container_count, -1):
                    self.si_shadow.click(
                        f"c:#panel{panel_index}-header [data-testid=container-options-button]",
                        name=f"{panel_index}集装箱操作按钮",
                    )
                    self.si_shadow.click(
                        f"x://*[@id='panel{panel_index}-header']//*[@id='split-button-menu']//li["
                        "normalize-space()='Delete Container']",
                        name=f"{panel_index}集装箱删除按钮",
                    )
                    time.sleep(1)
                container_ele = self.dom._find_eles(selectors.CONTAINER_ITEM)
                page_container_count = len(container_ele)
            if page_container_count != expected_container_count:
                raise FormValidationError(
                    f"官网 SI 集装箱数量与填写数量不一致 官网数量: {page_container_count} "
                    f"填写数量: {expected_container_count}"
                )

        for index, container in enumerate(containers):
            if self.splitOrConsolidatedBill:
                self.si_shadow.click(selectors.FREE_ADD_CONTAINER_BTN, name="集装箱添加按钮")
                time.sleep(1)
                self.si_shadow.select_by_word(
                    selectors.CONTAINER_TYPE_INPUT,
                    container.get("containerType"),
                    selectors.FREE_AGENCY_OPTIONS,
                    name=f"{index + 1}集装箱选择集装箱类型",
                )
            else:
                self._click_container_edit(index + 1)
                time.sleep(2)

            self._fill_container_number(index, container.get("containerNo"))
            if not self._is_empty_expected_value(container.get("sealNo")):
                self.si_shadow.input_text(
                    selectors.CONTAINER_SEAL_NO_INPUT,
                    container["sealNo"],
                    f"{index + 1} 集装箱Carrier Seal Number",
                )
            if not self._is_empty_expected_value(container.get("remarks")):
                self.si_shadow.input_text(
                    selectors.CONTAINER_COMMENTS_INPUT,
                    container["remarks"],
                    f"{index + 1} 集装箱Remarks",
                )
            self.si_shadow.click(selectors.CARGO_TAB, name=f"{index + 1}集装箱切换货物标签页")

            for cargo_index, cargo in enumerate(container.get("goods", []), start=1):
                cargo_ele = self._find_existing_cargo_item(index + 1, cargo_index)
                if cargo_ele:
                    cargo_ele.click()
                else:
                    self.si_shadow.click(
                        selectors.CARGO_ADD_BTN,
                        name=f"{index + 1}集装箱 {cargo_index}添加货物",
                    )
                    self.si_shadow.click(
                        selectors.CARGO_LIST_ITEM.format(cargo_index),
                        name=f"{index + 1}集装箱 {cargo_index}货物",
                    )
                time.sleep(2)
                actual_hs_code = self.si_shadow.get_value(selectors.CARGO_CODE)
                if actual_hs_code != cargo.get("hsCode"):
                    self.http.wait_api_finished(
                        url=(
                            selectors.SEARCH_FREE_LOCATION_API
                            if self.splitOrConsolidatedBill
                            else selectors.SEARCH_LOCATION_API
                        ),
                        method=("POST",),
                        trigger=lambda: self.si_shadow.input_text(
                            selectors.CARGO_CODE,
                            cargo.get("hsCode"),
                            f"{index + 1}集装箱 {cargo_index}货物HS Code",
                            blur=False,
                        ),
                        request_params={"operationName": "CommodityList"},
                        required=False,
                        name="获取HS Code接口"
                    )
                    options = self.si_shadow._find_eles(
                        selectors.CARGO_HS_OPTIONS, name="获取HS Code选项", required=False,
                        timeout=10,
                    )
                    matched = False
                    for option in options:
                        hs_code = (option.text or "").split("-", 1)[0].strip()
                        if hs_code == cargo.get("hsCode"):
                            option.click()
                            self.si_shadow.click(selectors.CARGO_CONFIRM, required=False)
                            matched = True
                            break
                    if not options or not matched:
                        raise BusinessError(f"找不到该hscode: {cargo.get('hsCode')} 获取options长度: {len(options)}")

                self.si_shadow.select_by_word(
                    selectors.CARGO_WEIGHT_UNIT,
                    cargo.get("grossWeightUnit"),
                    selectors.CARGO_WEIGHT_UNIT_OPTIONS,
                    name="选择Weight Unit",
                )
                time.sleep(1)
                self.si_shadow.input_text(
                    selectors.CARGO_WEIGHT,
                    cargo.get("grossWeight"),
                    f"{index + 1}集装箱 {cargo_index}货物Weight",
                )
                if not self._is_empty_expected_value(cargo.get("volume")):
                    self.si_shadow.select_by_word(
                        selectors.CARGO_VOLUME_UNIT,
                        cargo.get("volumeUnit"),
                        selectors.CARGO_VOLUME_UNIT_OPTIONS,
                    )
                    time.sleep(1)
                    self.si_shadow.input_text(
                        selectors.CARGO_VOLUME,
                        cargo["volume"],
                        f"{index + 1}集装箱 {cargo_index}货物Volume",
                    )
                self.si_shadow.select_by_word(
                    selectors.CARGO_PACKAGE_UNIT,
                    cargo.get("packageUnit"),
                    selectors.CARGO_PACKAGE_UNIT_OPTIONS,
                    name="选择Package Unit",
                )
                time.sleep(1)
                self.si_shadow.input_text(
                    selectors.CARGO_PACKAGE,
                    cargo.get("packages"),
                    f"{index + 1}集装箱 {cargo_index}货物NumberOfPackages",
                )
                self.si_shadow.input_text(
                    selectors.CARGO_DESC,
                    cargo.get("goodsDesc"),
                    f"{index + 1}集装箱 {cargo_index}货物Description",
                )
                self.si_shadow.input_text(
                    selectors.CARGO_MARKS,
                    cargo.get("marks"),
                    f"{index + 1}集装箱 {cargo_index}货物MarksAndNumbers",
                )

            self._verify_container_cargo(container, index)
            self.si_shadow.click(selectors.CONTAINER_SAVE_BTN, name=f"保存{index + 1}集装箱")
            if not self._wait_for_container_save():
                raise BusinessError(f"集装箱 {index + 1} 保存失败")

    def _click_container_edit(self: "MscgwSiTask", panel_index: int) -> None:
        options_button = f"c:#panel{panel_index}-header [data-testid=container-options-button]"
        edit_item = (
            f"x://*[@id='panel{panel_index}-header']//*[@id='split-button-menu']/li["
            "normalize-space()='Edit Container']"
        )
        edit_name = f"{panel_index}集装箱编辑按钮"
        max_retries = 3

        for attempt in range(max_retries + 1):
            if attempt:
                # 菜单可能在上一次等待超时后出现，先检查，避免再次点击把菜单关掉。
                if self.si_shadow.click(edit_item, name=edit_name, required=False, timeout=0):
                    return
                log(f"{edit_name}未出现，重新点击操作按钮（第 {attempt}/{max_retries} 次重试）")
            options_name = f"{panel_index}集装箱操作按钮"
            button = self.si_shadow._find(options_button, name=options_name)
            button.scroll.to_see(center=True)
            self.si_shadow.click(options_button, name=options_name)
            if self.si_shadow.click(edit_item, name=edit_name, required=attempt == max_retries):
                return

    def _find_existing_cargo_item(
        self: "MscgwSiTask", container_number: int, cargo_number: int, timeout: int = 15
    ):
        """等待货物列表渲染完成后查找指定序号的已有货物条目。

        网络慢时切换 Cargo 标签页后列表可能延迟渲染，若直接按不存在处理
        会误点 Add Cargo 变成新增货物。这里先等列表容器出现（加载完成
        信号），再查具体条目，超时仍未找到才返回 False 走新增流程。
        """
        name = f"第{container_number}个集装箱第{cargo_number}条已有货物"
        if not self.si_shadow._find(
            selectors.CARGO_LIST, required=False, timeout=timeout,
            name=f"第{container_number}个集装箱货物列表",
        ):
            return False
        return self.si_shadow._find(
            selectors.CARGO_LIST_ITEM.format(cargo_number), required=False, timeout=10,
            name=name,
        )

    def _wait_for_container_save(self: "MscgwSiTask") -> bool:
        for _ in range(50):
            save_dialog = self.si_shadow._find(selectors.CONTAINER_SAVE_BTN, required=False, timeout=0.5)
            if not save_dialog:
                return True
            time.sleep(1)
        return False

    def _fill_container_number(self: "MscgwSiTask", index: int, number: str) -> None:
        name = f"{index + 1} 集装箱Container Number"
        expected = str(number or "")
        if not expected.strip():
            raise BusinessError(f"集装箱 {index + 1} 箱号为空")

        def check_value():
            actual = self.si_shadow.get_value(selectors.CONTAINER_NUM_INPUT, required=False, timeout=0)
            if actual != expected:
                raise _ContainerNumberMismatch(f"{name} 回读不一致，预期 {expected}，实际 {actual!r}")

        def enter_number():
            self.si_shadow.input_text(selectors.CONTAINER_NUM_INPUT, expected, name)
            # 输入未生效时可能根本不会发请求，立即退出本轮监听。
            check_value()

        max_retries = 3
        for attempt in range(max_retries + 1):
            try:
                self.http.wait_api_finished(
                    url=(
                        selectors.SEARCH_FREE_LOCATION_API
                        if self.splitOrConsolidatedBill
                        else selectors.SEARCH_LOCATION_API
                    ),
                    method=("POST",),
                    trigger=enter_number,
                    request_params={"operationName": "ValidateContainerNumber"},
                    required=False,
                    name="校验箱号接口",
                )
                deadline = time.monotonic() + 5
                while True:
                    tip = self.si_shadow.get_text(
                        selectors.CONTAINER_NUM_VERIFY, required=False, timeout=0
                    ).strip()
                    # 异步刷新可能在输入后清空箱号。
                    check_value()
                    if tip == "Container verified!":
                        return
                    if tip:
                        raise BusinessError(f"集装箱 {index + 1} 号箱号检验失败官网提示:{tip}")
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise BusinessError(f"集装箱 {index + 1} 箱号校验超时，5 秒内未出现官网提示")
                    time.sleep(min(0.2, remaining))
            except _ContainerNumberMismatch as exc:
                if attempt == max_retries:
                    raise BusinessError(f"{exc}，已重试 {max_retries} 次") from exc
                log(f"{exc}，重新输入（第 {attempt + 1}/{max_retries} 次重试）")

    def _verify_container_cargo(self: "MscgwSiTask", container: dict, container_index: int) -> None:
        """在保存前校验箱信息与每条货物信息。"""
        container_number = container_index + 1
        container_path = ["containers", container_index]
        self.si_shadow.click(selectors.CONTAINER_TAB, name=f"第{container_number}个集装箱 Container 标签")
        time.sleep(3)
        for field_name, selector, name in (
            ("containerType", selectors.CONTAINER_TYPE_INPUT, "Container Type"),
            ("containerNo", selectors.CONTAINER_NUM_INPUT, "Container Number"),
            ("sealNo", selectors.CONTAINER_SEAL_NO_INPUT, "Carrier Seal Number"),
            ("remarks", selectors.CONTAINER_COMMENTS_INPUT, "Remarks"),
        ):
            self.verify_page_value(
                selector=selector,
                field_path=[*container_path, field_name],
                selector_type="value",
                page=self.si_shadow,
                name=f"第{container_number}个集装箱 {name}",
                skip_if_empty=field_name in {"sealNo", "remarks"},
            )

        self.si_shadow.click(selectors.CARGO_TAB, name=f"第{container_number}个集装箱 Cargo 标签")
        time.sleep(2)
        actual_cargo_count = len(
            self.si_shadow._find_eles(
                selectors.CARGO_LIST_ITEMS, required=False, timeout=5,
                name=f"第{container_number}个集装箱货物列表",
            )
        )
        expected_cargo_count = len(container.get("goods", []))
        if actual_cargo_count != expected_cargo_count:
            raise FormValidationError(
                f"第{container_number}个集装箱货物数量与填写数量不一致 "
                f"官网数量: {actual_cargo_count} 填写数量: {expected_cargo_count}"
            )
        for cargo_index, cargo in enumerate(container.get("goods", [])):
            cargo_number = cargo_index + 1
            self.si_shadow.click(
                selectors.CARGO_LIST_ITEM.format(cargo_number),
                name=f"第{container_number}个集装箱第{cargo_number}条货物",
            )
            self._verify_cargo(container_index, cargo_index, cargo)

    def _verify_cargo(
        self: "MscgwSiTask", container_index: int, cargo_index: int, cargo: dict
    ) -> None:
        """校验当前货物标签字段。"""
        container_number = container_index + 1
        cargo_number = cargo_index + 1
        cargo_path = ["containers", container_index, "goods", cargo_index]
        volume_is_empty = self._is_empty_expected_value(cargo.get("volume"))
        for field_name, selector, name, selector_type in (
            ("hsCode", selectors.CARGO_CODE, "HS Code", "value"),
            ("grossWeightUnit", selectors.CARGO_WEIGHT_UNIT_TEXT, "Gross Weight Unit", "text"),
            ("grossWeight", selectors.CARGO_WEIGHT, "Gross Cargo Weight", "value"),
            ("volumeUnit", selectors.CARGO_VOLUME_UNIT_TEXT, "Volume Unit", "text"),
            ("volume", selectors.CARGO_VOLUME, "Volume", "value"),
            ("packageUnit", selectors.CARGO_PACKAGE_UNIT, "Package Type", "value"),
            ("packages", selectors.CARGO_PACKAGE, "No. of Packages", "value"),
            ("marks", selectors.CARGO_MARKS, "Marks & Numbers", "value"),
            ("goodsDesc", selectors.CARGO_DESC, "Description", "value"),
        ):
            field_path = [*cargo_path, field_name]
            if field_name == "volumeUnit" and volume_is_empty:
                self.verify_page_value(
                    selector=selector,
                    field_path=field_path,
                    selector_type=selector_type,
                    page=self.si_shadow,
                    name=f"第{container_number}个集装箱第{cargo_number}条货物 {name}",
                    expected_value=None,
                    skip_if_empty=True,
                )
                continue
            self.verify_page_value(
                selector=selector,
                field_path=field_path,
                selector_type=selector_type,
                page=self.si_shadow,
                name=f"第{container_number}个集装箱第{cargo_number}条货物 {name}",
                skip_if_empty=field_name == "volume",
            )
