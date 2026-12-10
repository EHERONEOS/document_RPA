"""SNLWY 共享配置、步骤日志与页面控件操作。"""

from contextlib import contextmanager
import time
import traceback

from app.core.task.base_task import BaseRpaTask
from app.core.task.context import TaskContext
from app.core.task.errors import ElementOperationError
from app.spider.SNLWY import selectors
from app.spider.SNLWY.actions.login import LoginMixin
from app.spider.common.field_verify import FieldVerificationMixin


class SnlwyBase(FieldVerificationMixin, LoginMixin, BaseRpaTask):
    """复用 SNLWY 账号的 Cookie 和登录流程。"""

    carrier_code = "SNLWY"
    use_proxy = True
    login_url = selectors.LOGIN_URL
    index_url = selectors.INDEX_URL
    screenshot_expand_root_selector = ".si-detail"

    def __init__(self, context: TaskContext, **kwargs):
        super().__init__(context, **kwargs)
        account_identity = self.website_info.get("websiteAccount")
        self.session_redis_key = f"session:snlwy_{account_identity or 'default'}"

    def login(self) -> None:
        """接管浏览器后先取消遗留保函弹窗，再跳转首页校验登录。"""
        self._cancel_loi_upload_dialog()
        super().login()

    def _cancel_loi_upload_dialog(self) -> None:
        """仅取消可见的保函上传弹窗，避免遗留遮罩影响 SI 和 SI_LOI。"""
        def visible_dialogs():
            return [dialog for dialog in self.dom._find_eles(
                selectors.LOI_DIALOG, "遗留保函上传弹窗", required=False, timeout=0,
            ) if dialog.run_js("""
                const overlay = this.closest('.el-overlay') || this;
                return getComputedStyle(overlay).display !== 'none'
                    && getComputedStyle(overlay).visibility !== 'hidden'
                    && this.getClientRects().length > 0;
            """)]

        dialogs = visible_dialogs()
        if not dialogs:
            return
        for dialog in dialogs:
            button = dialog.ele(selectors.LOI_DIALOG_CANCEL, timeout=1)
            if not button:
                raise ElementOperationError("保函上传弹窗未找到取消按钮")
            button.click()
        deadline = time.monotonic() + 5
        while visible_dialogs():
            if time.monotonic() >= deadline:
                raise ElementOperationError("取消保函上传弹窗后，弹窗仍未关闭")
            time.sleep(0.1)
        self.logger.info("[SNLWY] 已取消遗留保函上传弹窗")

    @contextmanager
    def _step(self, name: str):
        """记录步骤开始、耗时和失败现场；保留原异常类型与错误码。"""
        started = time.monotonic()
        self.logger.info(f"[SNLWY][{name}][开始]")
        try:
            yield
        except Exception as exc:
            self.logger.error(
                f"[SNLWY][{name}][失败] 耗时={time.monotonic() - started:.2f}秒 "
                f"异常={type(exc).__name__}: {exc}\n{traceback.format_exc()}"
            )
            # 失败截图与结果回传由 BaseRpaTask 统一处理，此处只补充业务上下文。
            raise
        else:
            self.logger.info(f"[SNLWY][{name}][完成] 耗时={time.monotonic() - started:.2f}秒")

    def _is_checkbox_checked(self, selector: str, label: str) -> bool:
        """读取 Element Plus 复选框选中态，选中时 label class 含 is-checked。"""
        element = self.dom._find(selector, label)
        return "is-checked" in (element.attr("class") or "")

    def _set_checkbox_if_needed(self, selector: str, label: str, expected: bool) -> None:
        """复选框选中状态与预期不一致时点击切换。"""
        if self._is_checkbox_checked(selector, label) != expected:
            self.dom.click(selector, label)
