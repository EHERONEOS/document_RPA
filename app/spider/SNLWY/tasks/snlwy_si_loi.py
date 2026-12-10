"""SNLWY SI_LOI 保函填单与确认任务。"""

from __future__ import annotations

from app.core.task.context import TaskContext
from app.core.task.errors import BusinessError, FormValidationError
from app.spider.SNLWY.base import SnlwyBase
from app.spider.SNLWY import selectors
from app.spider.SNLWY.actions.si_navigation import SiNavigationMixin
from app.spider.SNLWY.actions.si_fill_requirement import SiFillRequirementMixin
from app.spider.SNLWY.actions.si_loi import SiLoiMixin


class SnlwySiLoiTask(
    SiLoiMixin,
    SiNavigationMixin,
    # 复用现有附件下载及本地临时文件清理方法。
    SiFillRequirementMixin,
    SnlwyBase,
):
    """执行 SNLWY SI_LOI 业务。"""

    enable_record = True
    job_type = "SI_LOI"

    def __init__(self, context: TaskContext):
        super().__init__(context)
        self.content = context.content or {}
        self.remain_content = context.remain_content or {}

    def execute_business(self) -> None:
        """查询提单后按类型填单，数量核验通过后点击弹窗确定。"""
        with self._step("01 检查保函下发数据"):
            bl_no, groups = self._validate_loi_input()

        with self._step("02 查询提单并打开保函上传"):
            self._open_loi_dialog(bl_no)

        with self._step("03 选择保函文件类型"):
            self._select_loi_types(list(groups))

        for file_type, files in groups.items():
            with self._step(f"04 上传保函 {file_type}"):
                self._fill_loi_files(file_type, files)

        with self._step("05 校验各类型文件数量"):
            for file_type, files in groups.items():
                count = self._loi_attachment_count(file_type)
                if count != len(files):
                    raise FormValidationError(f"{file_type}文件数量校验失败，实际{count}个，期望{len(files)}个")
        with self._step("04 FREE TIME提交"):
            self.upload_record_files_on_failure = True
            self.capture_business_screenshot("BEFORE_SUBMIT_IMG", "提交前")
            raise BusinessError("试单等待RPA确认")
            self.dom.click(selectors.LOI_DIALOG_CONFIRM, "保函上传确定")
            self.capture_business_screenshot("AFTER_SUBMIT_IMG", "提交后")


def snlwy_si_loi(context):
    """提供给 SNLWY SI_LOI 队列共用的任务入口。"""
    return SnlwySiLoiTask(context).run()
