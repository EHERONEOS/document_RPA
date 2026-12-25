"""SNLWY SI_LOI 保函填单与确认任务。"""

from __future__ import annotations

from DrissionPage.errors import BaseError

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
        """查询提单后按类型填单，核验数量并确认上传结果。"""
        with self._step("01 检查保函下发数据"):
            bl_no, groups = self._validate_loi_input()

        with self._step("02 查询提单并打开保函上传"):
            if self._open_loi_dialog(bl_no) is False:
                self.success_code = 2002
                self.remain_content = {}
                return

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
        with self._step("06 保函上传提交"):
            self.upload_record_files_on_failure = True
            self.capture_business_screenshot("BEFORE_SUBMIT_IMG", "提交前")
            self._submit_loi()
            self.capture_business_screenshot("AFTER_SUBMIT_IMG", "提交后")
        self.remain_content = {}

    def _submit_loi(self) -> None:
        """点击确定并等待本次提交的文件上传成功提示。"""
        self.page.run_js("""
            const selector = '.el-message--success, .el-message--error';
            const previous = new WeakSet(document.querySelectorAll(selector));
            const result = {success: false, errors: new Set()};
            const observer = new MutationObserver(() => {
                for (const message of document.querySelectorAll(selector)) {
                    if (previous.has(message)) continue;
                    const text = (message.innerText || message.textContent || '').trim();
                    if (!text) continue;
                    if (message.matches('.el-message--error')) result.errors.add(text);
                    if (message.matches('.el-message--success') && text === '文件上传成功') {
                        result.success = true;
                    }
                }
            });
            observer.observe(document.documentElement, {
                childList: true, subtree: true, characterData: true,
                attributes: true, attributeFilter: ['class']
            });
            window.__snlwyLoiSubmit = {result, observer};
        """)
        try:
            self.dom.click(selectors.LOI_DIALOG_CONFIRM, "保函上传确定")

            def submitted():
                status = self.page.run_js("""
                    const result = window.__snlwyLoiSubmit?.result;
                    return {success: result?.success ?? false,
                            error: result ? [...result.errors].join('；') : ''};
                """)
                if status["error"]:
                    raise BusinessError(f"保函上传失败，官网提示：{status['error']}")
                return status["success"]

            self._wait_loi(submitted, "保函上传提交后未检测到“文件上传成功”提示", timeout=60)
        finally:
            try:
                self.page.run_js("""
                    window.__snlwyLoiSubmit?.observer.disconnect();
                    delete window.__snlwyLoiSubmit;
                """)
            except BaseError:
                # 页面跳转后，监听器随原文档销毁。
                pass


def snlwy_si_loi(context):
    """提供给 SNLWY SI_LOI 队列共用的任务入口。"""
    return SnlwySiLoiTask(context).run()
