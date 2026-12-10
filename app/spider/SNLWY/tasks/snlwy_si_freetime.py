"""SNLWY FREE TIME独立队列任务。"""

from __future__ import annotations

from DrissionPage.errors import BaseError

from app.core.task.context import TaskContext
from app.core.task.errors import BusinessError
from app.spider.SNLWY import selectors
from app.spider.SNLWY.base import SnlwyBase
from app.spider.SNLWY.actions.si_free_time_apply import SiFreeTimeApplyMixin
from app.spider.SNLWY.actions.si_fill_requirement import SiFillRequirementMixin


class SnlwySiFreeTimeTask(
    SiFreeTimeApplyMixin,
    # 复用现有附件下载和临时文件清理方法。
    SiFillRequirementMixin,
    SnlwyBase,
):
    """独立查询、填写、校验并提交FREE TIME申请。"""

    enable_record = True
    job_type = "SI_FREETIME"
    screenshot_expand_root_selector = ".late-fee-drawer"

    def __init__(self, context: TaskContext):
        super().__init__(context)
        self.content = context.content or {}
        self.remain_content = context.remain_content or {}

    def execute_business(self) -> None:
        with self._step("01 检查FREE TIME下发数据"):
            self._validate_input()

        with self._step("02 FREE TIME申请填单"):
            self._free_time_apply()

        # with self._step("03 FREE TIME漏填检查"):
        #     self.raise_if_unfilled_fields("FREE TIME填单完成后")

        # with self._step("04 FREE TIME提交"):
        #     self.upload_record_files_on_failure = True
        #     self.capture_business_screenshot("BEFORE_SUBMIT_IMG", "提交前")
        #     self._submit_free_time()
        #     self.capture_business_screenshot("AFTER_SUBMIT_IMG", "提交后")

    def _validate_input(self) -> None:
        if not isinstance(self.content, dict):
            raise BusinessError("下发content必须是对象")
        _, items = self._validate_free_time_input()
        if not items:
            raise BusinessError("下发freeTimeContainers必须是非空列表")

    def _submit_free_time(self) -> None:
        """最终检查通过后提交待申请列表，等待本次操作的新提示。"""
        if not self.dom._find_eles(
            selectors.FREE_TIME_DRAFT_GRID + "//*[@data-row-id]",
            "FREE TIME待提交申请", required=False, timeout=1,
        ):
            raise BusinessError("FREE TIME待提交申请为空，停止提交")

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
                    if (message.matches('.el-message--success')) result.success = true;
                }
            });
            observer.observe(document.documentElement, {
                childList: true, subtree: true, characterData: true,
                attributes: true, attributeFilter: ['class']
            });
            window.__snlwyFreeTimeSubmit = {result, observer};
        """)
        try:
            self.dom.click(selectors.FREE_TIME_SUBMIT, "FREE TIME最终提交")

            def submitted():
                status = self.page.run_js("""
                    const result = window.__snlwyFreeTimeSubmit?.result;
                    return {success: result?.success ?? false,
                            error: result ? [...result.errors].join('；') : ''};
                """)
                if status["error"]:
                    raise BusinessError(f"FREE TIME提交失败，官网提示：{status['error']}")
                return status["success"]

            self._wait_free_time(submitted, "FREE TIME提交后未检测到成功提示", timeout=60)
        finally:
            try:
                self.page.run_js("""
                    window.__snlwyFreeTimeSubmit?.observer.disconnect();
                    delete window.__snlwyFreeTimeSubmit;
                """)
            except BaseError:
                # 官网跳转后监听器随原文档销毁。
                pass


def snlwy_si_freetime(context):
    """WNQ_SNLWY_SI_FREETIME与FZ_SNLWY_SI_FREETIME共用入口。"""
    return SnlwySiFreeTimeTask(context).run()
