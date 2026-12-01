"""MSCGW SI 页面导航与地点搜索。"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from typing import TYPE_CHECKING

from DrissionPage._functions.keys import Keys

from app.core.task.errors import BusinessError, FormValidationError
from app.spider.MSCGW import selectors
from app.spider.common.cloud_file import download_cloud_file

if TYPE_CHECKING:
    from app.spider.MSCGW.tasks.mscgw_vgm import MscgwVgmTask


class VgmFillFormMixin:
    """封装 VGM 各类填单页面的填写。"""


    def _goto_navigation(self: "MscgwVgmTask") -> None:
        """跳转至导航页面。"""
        self._goto_submit_vgm(self.content["bookingNo"])

    def _goto_submit_vgm(self: "MscgwVgmTask", bookingNo: str) -> None:
        """跳转至 VGM 填单页面。"""
        self.page.get(selectors.SUBMIT_VGM_URL)
        self.page._wait_loaded()
        self.vgm_shadow = self.dom.get_shadow_root(selectors.SUBMIT_VGM_SHADOW)
        # self.vgm_shadow.click(selectors.CLOSE_BUTTON,timeout=10,required=False)

    
    def _fill_vgm_form(self: "MscgwVgmTask") -> None:
        """填写 VGM 填单页面。"""
        booking_no = self.content["bookingNo"]
        self.vgm_shadow.input_text(
            selectors.VGM_BOOKING_INPUT,
            booking_no,
            name="订舱号或提单号",
        )
        signature_ready = self.vgm_shadow._find(
            selectors.VGM_SIGNATURE_ENABLED,
            name="签名",
            required=False,
            timeout=0,
        )
        if not signature_ready:
            validation_result = self.vgm_shadow._find(
                selectors.VGM_BOOKING_VALIDATION_RESULT,
                name="订舱号或提单号校验结果",
                timeout=15,
            )
            if validation_result.tag == "p":
                raise BusinessError(
                    f"订舱号或提单号 {booking_no} 无效：{selectors.VGM_INVALID_BOOKING_MESSAGE}"
                )

        self.vgm_shadow.input_text(
            selectors.VGM_SIGNATURE_INPUT,
            self.content["signature"],
            name="签名",
        )
        self.vgm_shadow.input_text(
            selectors.VGM_WEIGHTING_PARTY_INPUT,
            self.content["weightingParty"],
            name="责任方名称",
            timeout=15,
        )

    def _fill_vgm_containers(self: "MscgwVgmTask") -> list[int]:
        """有模板时导入，否则逐行填写，返回下发箱号对应的页面行索引。"""
        containers = self.content.get("containers") or []
        files = self.content.get("cloudFileList")
        if files is not None and not isinstance(files, list):
            raise BusinessError("cloudFileList 必须是列表")
        if containers:
            row_count, rows_by_number, empty_rows = self._read_vgm_container_rows()
            self._verify_booking_container_numbers(containers, rows_by_number)
        if files:
            return self._upload_vgm_containers(files, containers)
        if not containers:
            return []

        row_indexes = []
        for container in containers:
            number = container["containerNo"].strip().upper()
            unit = container["weightUnit"].strip()
            if unit not in ("Kgs", "Lbs"):
                raise BusinessError(f"箱号 {number} 的 VGM 单位不支持：{unit}")

            index = rows_by_number.get(number)
            if index is None:
                if empty_rows:
                    index = empty_rows.pop(0)
                else:
                    last_row = self._vgm_container_row(row_count - 1)
                    self.vgm_shadow.click(last_row + selectors.VGM_CONTAINER_ROW_MENU, name="箱行菜单")
                    self.vgm_shadow.click(selectors.VGM_CONTAINER_ADD_ROW, name="添加箱行")
                    index = row_count
                    row_count += 1

                row = self._vgm_container_row(index)
                self._fill_vgm_container_cell(row + selectors.VGM_CONTAINER_NUMBER_CELL, number, "箱号")
                rows_by_number[number] = index

            row = self._vgm_container_row(index)
            self.vgm_shadow.click(row + selectors.VGM_CONTAINER_UNIT, name="VGM 重量单位")
            unit_option = selectors.VGM_CONTAINER_UNIT_OPTION.format(unit=unit)
            unit_name = f"重量单位 {unit}"
            option = self.vgm_shadow._find(unit_option, name=unit_name)
            self.vgm_shadow.click(unit_option, name=unit_name)
            # MUI 关闭动画期间仍会拦截下方单元格的鼠标事件。
            option.wait.deleted(timeout=5, raise_err=True)
            self._fill_vgm_container_cell(
                row + selectors.VGM_CONTAINER_WEIGHT_CELL, container["weight"], "VGM 重量"
            )
            row_indexes.append(index)
        return row_indexes

    def _verify_booking_container_numbers(
        self: "MscgwVgmTask", containers: list, rows_by_number: dict[str, int]
    ) -> None:
        for number, index in rows_by_number.items():
            if index >= len(containers):
                continue
            expected_number = containers[index]["containerNo"].strip().upper()
            if number == expected_number:
                continue
            row = self._vgm_container_row(index)
            if self.vgm_shadow._find(
                row + selectors.VGM_CONTAINER_NUMBER_READONLY, required=False, timeout=0
            ):
                raise FormValidationError(
                    f"第 {index + 1} 行订舱自带箱号与下发箱号不一致，"
                    f"页面只读箱号：{number}，下发箱号：{expected_number}"
                )

    def _read_vgm_container_rows(self: "MscgwVgmTask") -> tuple[int, dict[str, int], list[int]]:
        grid = self.vgm_shadow._find(selectors.VGM_CONTAINER_GRID, name="VGM 箱列表")
        row_count = int(grid.attr("aria-rowcount")) - 1  # ARIA 行数包含列标题。
        rows_by_number = {}
        empty_rows = []
        for index in range(row_count):
            row = self._vgm_container_row(index)
            number = self.vgm_shadow.get_text(
                row + selectors.VGM_CONTAINER_NUMBER_CELL, name="箱号"
            ).strip().upper()
            if number:
                rows_by_number[number] = index
            else:
                empty_rows.append(index)
        return row_count, rows_by_number, empty_rows

    def _upload_vgm_containers(self: "MscgwVgmTask", files: list, containers: list) -> list[int]:
        if len(files) != 1:
            raise BusinessError("VGM 导入需要一份包含全部箱信息的模板")
        if not containers:
            raise BusinessError("VGM 文件导入缺少用于页面校验的下发箱信息")

        item = files[0]
        if not isinstance(item, dict):
            raise BusinessError("VGM 模板附件必须是对象")
        filename = Path(str(item.get("filename") or "")).name
        if filename in ("", ".", ".."):
            raise BusinessError("VGM 模板附件缺少文件名")

        with TemporaryDirectory(prefix="mscgw-vgm-") as temp_dir:
            local_path = download_cloud_file(item, Path(temp_dir) / filename)
            button = self.vgm_shadow._find(selectors.VGM_CONTAINER_UPLOAD, name="上传 VGM 模板")
            button.click.to_upload(str(local_path))
            return self._wait_for_vgm_import(containers)

    def _wait_for_vgm_import(self: "MscgwVgmTask", containers: list) -> list[int]:
        numbers = [item["containerNo"].strip().upper() for item in containers]
        deadline = monotonic() + 15
        while True:
            _, rows_by_number, _ = self._read_vgm_container_rows()
            missing = [number for number in numbers if number not in rows_by_number]
            if not missing:
                row_indexes = [rows_by_number[number] for number in numbers]
                if all(
                    self.vgm_shadow.get_text(
                        row + cell, name="导入的 VGM 箱信息"
                    ) == expected
                    for container, index in zip(containers, row_indexes)
                    for row in (self._vgm_container_row(index),)
                    for cell, expected in (
                        (selectors.VGM_CONTAINER_WEIGHT_CELL, str(container["weight"])),
                        (selectors.VGM_CONTAINER_UNIT, container["weightUnit"].strip()),
                    )
                ):
                    return row_indexes
            if monotonic() >= deadline:
                if missing:
                    raise FormValidationError(f"VGM 模板导入后页面缺少箱号：{missing}")
                return row_indexes  # 由原有回读校验报告实际值与下发值的差异。
            sleep(0.25)

    def _verify_vgm_form(self: "MscgwVgmTask", row_indexes: list[int]) -> None:
        """全部填写完成后，回读表单和各箱行已提交到表格的值。"""
        for field, locator, name in (
            ("bookingNo", selectors.VGM_BOOKING_INPUT, "订舱号或提单号"),
            ("signature", selectors.VGM_SIGNATURE_INPUT, "签名"),
            ("weightingParty", selectors.VGM_WEIGHTING_PARTY_INPUT, "责任方名称"),
        ):
            self.verify_page_value(
                selector=locator, field_path=field, page=self.vgm_shadow, name=name
            )

        containers = self.content.get("containers") or []
        if not containers:
            self.mark_field_done("containers")

        for index, (container, row_index) in enumerate(zip(containers, row_indexes, strict=True)):
            row = self._vgm_container_row(row_index)
            number = container["containerNo"].strip().upper()
            row_name = f"第 {index + 1} 条箱信息（{number}）"
            warnings = []
            for cell, name in (
                (selectors.VGM_CONTAINER_NUMBER_CELL, "箱号"),
                (selectors.VGM_CONTAINER_WEIGHT_CELL, "VGM 重量"),
            ):
                icon = self.vgm_shadow._find(
                    row + cell + selectors.VGM_CONTAINER_ERROR_ICON,
                    name=f"{row_name}{name}校验图标",
                    required=False,
                    timeout=0,
                )
                if icon:
                    message = icon.attr("aria-label") or "页面显示红色校验警示"
                    warnings.append(f"{name}：{message}")
            if warnings:
                raise FormValidationError(f"{row_name}校验失败：{'；'.join(warnings)}")

            for field, cell, name, expected in (
                ("containerNo", selectors.VGM_CONTAINER_NUMBER_CELL, "箱号", number),
                ("weight", selectors.VGM_CONTAINER_WEIGHT_CELL, "VGM 重量", container["weight"]),
                ("weightUnit", selectors.VGM_CONTAINER_UNIT, "VGM 重量单位", container["weightUnit"].strip()),
            ):
                self.verify_page_value(
                    selector=row + cell,
                    field_path=["containers", index, field],
                    selector_type="text",
                    page=self.vgm_shadow,
                    name=f"{row_name}{name}",
                    expected_value=expected,
                )

    def _vgm_container_row(self: "MscgwVgmTask", index: int) -> str:
        row = selectors.VGM_CONTAINER_ROW.format(index=index)
        if not self.vgm_shadow._find(row, required=False, timeout=0):
            scroller = self.vgm_shadow._find(selectors.VGM_CONTAINER_SCROLLER, name="箱列表滚动区")
            scroller.run_js(
                """
                const row = this.querySelector('[data-rowindex]');
                if (row) this.scrollTop = row.offsetHeight * arguments[0];
                """,
                index,
            )
            self.vgm_shadow._find(row, name=f"第 {index + 1} 个箱行")
        return row

    def _fill_vgm_container_cell(self: "MscgwVgmTask", cell: str, value, name: str) -> None:
        self.vgm_shadow._find(cell, name=name).click.multi(2)
        editor = cell + selectors.VGM_CONTAINER_CELL_EDITOR
        self.vgm_shadow.input_text(editor, value, name=name, blur=False)
        editor_element = self.vgm_shadow._find(editor, name=name)
        editor_element.input(Keys.ENTER)
        editor_element.wait.deleted(timeout=5, raise_err=True)


    def save_submit(self: "MscgwVgmTask") -> None:
        """提交 VGM 表单。"""
        submit_btn = self.vgm_shadow._find(selectors.VGM_SUBMIT_BUTTON, name="提交VGM")
        if not submit_btn.states.is_clickable:
            raise FormValidationError("提交按钮不可点击")
        raise FormValidationError("试单请通知RPA处理")
        # submit_btn.click(by_js=True)
