"""MSCGW Shipping Instruction 任务。"""

from __future__ import annotations

from app.core.task.context import TaskContext
from app.spider.MSCGW import selectors
from app.spider.MSCGW.base import MscgwBase

from app.spider.MSCGW.actions.vgm_fill_form import VgmFillFormMixin



class MscgwVgmTask(
    VgmFillFormMixin,
    MscgwBase,
):
    """执行 MSCGW VGM 业务。"""

    enable_record = True
    job_type = "VGM"
    ignored_unfilled_fields = [
        *MscgwBase.ignored_unfilled_fields,
        "blankBill", "splitBill", "consolidatedBill","isDeleteExtraContainer"
    ]

    def __init__(self, context: TaskContext):
        super().__init__(context)
        self.content = context.content or {}
        self.remain_content = context.remain_content or {}

    def execute_business(self) -> None:
        """按页面流程编排各个 SI 操作 Mixin。"""

        self._goto_navigation()
        self._fill_vgm_form()
        row_indexes = self._fill_vgm_containers()
        self._verify_vgm_form(row_indexes)
        self.mark_field_done("cloudFileList")
        self.raise_if_unfilled_fields(stage="VGM 填单流程")

        self.capture_business_screenshot("BEFORE_SUBMIT_IMG", "提交前")
        self.upload_record_files_on_failure = True
        self.save_submit()
        self.capture_business_screenshot("AFTER_SUBMIT_IMG", "提交后")


def mscgw_vgm(context):
    """提供给 MSCGW VGM 队列共用的任务入口。"""
    return MscgwVgmTask(context).run()
