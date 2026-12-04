"""SNLWY SI 保存、预览下载与提交。"""

from __future__ import annotations

import re
import time
from datetime import datetime
from typing import TYPE_CHECKING

from DrissionPage.errors import BaseError

from app.core.logging.logger import log
from app.core.task.errors import BusinessError, ElementNotFoundError, ElementOperationError
from app.spider.SNLWY import selectors

if TYPE_CHECKING:
    from app.spider.SNLWY.tasks.snlwy_si import SnlwySiTask


class SiSaveSubmitMixin:
    """封装 SI 保存、预览下载和直接提交。"""

    def _build_draft_file_stem(self: "SnlwySiTask") -> str:
        safe_queue_name = re.sub(r"[^A-Za-z0-9_-]+", "_", self.context.queue_name).strip("_") or "task"
        safe_job_no = re.sub(r"[^A-Za-z0-9_-]+", "_", str(self.job_no)).strip("_") or "unknown"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{safe_queue_name}_{safe_job_no}_{timestamp}"

    def save_submit(self: "SnlwySiTask") -> None:
        """保存并提交。"""
        self.dom.click(selectors.SAVE_BUTTON, name="存草稿按钮")
        # 保存通过异步接口完成，doc_loaded() 不会等待遮罩及表单重新渲染。
        self.download_draft(after_save=True)
        if self.context.rpa_operate == "SUBMIT_DIRECT":
            self.page.run_js("""
                const selector = '.el-message--success, .el-message--error';
                const previous = new WeakSet(document.querySelectorAll(selector));
                const result = {errors: new Set(), success: false};
                const observer = new MutationObserver(() => {
                    for (const message of document.querySelectorAll(selector)) {
                        if (previous.has(message)) continue;
                        const text = (message.innerText || message.textContent || '').trim();
                        if (!text) continue;
                        if (message.matches('.el-message--error')) result.errors.add(text);
                        if (message.matches('.el-message--success') && text === '操作成功') {
                            result.success = true;
                        }
                    }
                });
                observer.observe(document.documentElement, {
                    childList: true, subtree: true, characterData: true,
                    attributes: true, attributeFilter: ['class']
                });
                window.__snlwySubmitResult = {result, observer};
            """)
            try:
                self.dom.click(selectors.SUBMIT_BUTTON, name="提交按钮")
                self._wait_submit_result()
            finally:
                try:
                    self.page.run_js("""
                        window.__snlwySubmitResult?.observer.disconnect();
                        delete window.__snlwySubmitResult;
                    """)
                except BaseError:
                    # 页面切换后，原页面的监听器已随文档销毁。
                    pass

    def _click_submit_confirm(self: "SnlwySiTask", attempt: int) -> tuple[str, dict]:
        """在点击前采样按钮落点，保留驱动的实际返回结果。"""
        selector = selectors.SUBMIT_CONFIRM_BUTTON
        name = f"提交确认按钮（第{attempt}次）"
        probe = {}
        try:
            button = self.dom._find(selector, name=name)
            try:
                probe = button.run_js("""
                    const rect = this.getBoundingClientRect();
                    const x = rect.left + rect.width / 2;
                    const top = document.elementFromPoint(x, rect.top + 3);
                    const center = document.elementFromPoint(x, rect.top + rect.height / 2);
                    const label = el => el ? el.tagName + (
                        el.classList.length ? '.' + [...el.classList].join('.') : ''
                    ) : null;
                    return {
                        matches: document.evaluate(arguments[0], document, null,
                            XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null).snapshotLength,
                        disabled: this.matches(':disabled') || this.getAttribute('aria-disabled') === 'true',
                        inSubmitDialog: this.closest('.el-message-box')?.textContent.includes('是否提交') ?? false,
                        top: label(top),
                        center: label(center),
                        topHits: this.contains(top),
                        centerHits: this.contains(center)
                    };
                """, selector.removeprefix("x:"))
            except BaseError as exc:
                probe = {"采样异常": type(exc).__name__}
            if not button.states.is_clickable:
                raise ElementOperationError(f"{name}元素不可点击：{selector}；等待=5s")
            log(f"点击{name}")
            started_at = time.perf_counter()
            try:
                result = button.click(by_js=True, wait_stop=False, timeout=5)
            finally:
                elapsed = time.perf_counter() - started_at
                log(f"{name}点击调用耗时={elapsed:.2f}秒")
        except (ElementNotFoundError, ElementOperationError, BaseError) as exc:
            log(f"{name}点击异常：{type(exc).__name__}；点击前={probe}")
            raise

        if result is False:
            reason = "驱动返回点击失败"
        elif probe.get("inSubmitDialog") is False:
            reason = "定位到的按钮不在提交确认弹窗内"
        elif probe.get("disabled"):
            reason = "点击前按钮处于禁用状态"
        elif probe.get("centerHits") or probe.get("topHits"):
            reason = "落点探测命中按钮，实际事件及官网响应待核对"
        elif probe.get("center") or probe.get("top"):
            reason = "探测点被其他元素覆盖"
        else:
            reason = "未取得按钮落点"
        return reason, probe

    def _wait_submit_result(self: "SnlwySiTask", timeout: float = 60) -> None:
        """等待官网提示，确认弹窗仍打开时最多点击三次。"""
        attempts = 0
        fee_confirmed = False
        reason, probe = "未检测到提交确认弹窗", {}
        deadline = time.monotonic() + timeout
        retry_interval = 10
        next_retry_at = None
        confirm_xpath = selectors.SUBMIT_CONFIRM_BUTTON.removeprefix("x:")
        while time.monotonic() < deadline:
            try:
                status = self.page.run_js("""
                    const result = window.__snlwySubmitResult?.result;
                    const visible = el => el.getClientRects().length > 0 &&
                        getComputedStyle(el).visibility === 'visible';
                    const button = document.evaluate(arguments[0], document, null,
                        XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
                    const dialog = button?.closest('.el-message-box');
                    const feeDialogVisible = Array.from(document.querySelectorAll(
                        '.el-message-box.lading-check-cntr-confirm-box'
                    )).some(visible);
                    return {
                        success: result?.success ?? false,
                        error: result ? [...result.errors].join('；') : '',
                        dialog_visible: Boolean(dialog && visible(dialog) && visible(button)),
                        fee_dialog_visible: feeDialogVisible
                    };
                """, confirm_xpath)
            except BaseError:
                # 提交后页面切换时，JS 上下文可能暂时不可用。
                time.sleep(0.2)
                continue
            if status['error']:
                raise ElementOperationError(f"官网提示：{status['error']}")
            if status['success']:
                return
            if attempts > 0 and status.get('fee_dialog_visible'):
                if not self.continue_to_submit:
                    raise BusinessError("提交出现弹窗确认是否继续提交")
                if not fee_confirmed:
                    self.dom.click(
                        "x://div[contains(concat(' ',normalize-space(@class),' '),"
                        "' lading-check-cntr-confirm-box ')]"
                        "//button[normalize-space(.)='继续提交']",
                        name="费用提示继续提交按钮",
                    )
                    fee_confirmed = True
                time.sleep(0.2)
                continue
            if attempts == 0 and status['dialog_visible']:
                attempts = 1
                reason, probe = self._click_submit_confirm(attempts)
                next_retry_at = time.monotonic() + retry_interval
            elif next_retry_at is not None and time.monotonic() >= next_retry_at:
                if not status['dialog_visible']:
                    next_retry_at = None
                else:
                    log(
                        f"提交确认按钮（第{attempts}次）点击后{retry_interval}s无官网结果，"
                        f"弹窗仍可见；判断={reason}；点击前={probe}"
                    )
                    if attempts >= 3:
                        raise ElementOperationError(
                            f"已点击{attempts}次提交确认按钮，弹窗仍未关闭且未检测到提交成功提示"
                        )
                    attempts += 1
                    reason, probe = self._click_submit_confirm(attempts)
                    next_retry_at = time.monotonic() + retry_interval
            time.sleep(0.2)
        log(
            f"提交确认按钮（第{attempts}次）等待官网结果超时；"
            f"判断={reason}；点击前={probe}"
        )
        raise ElementOperationError(f"未检测到提交成功提示（操作成功）：等待={timeout}s")

    def _wait_draft_ready(
        self: "SnlwySiTask", *, after_save: bool = False, timeout: float = 60
    ):
        """记住短暂的保存成功提示，等刷新结束后返回当前页面的预览按钮。"""
        deadline = time.monotonic() + timeout
        save_succeeded = not after_save
        ready_since = None
        reason = "未检测到保存成功提示" if after_save else "预览件按钮未就绪"
        while time.monotonic() < deadline:
            try:
                status = self.page.run_js("""
                    const visible = el => el.getClientRects().length > 0 &&
                        getComputedStyle(el).visibility !== 'hidden';
                    const messages = selector => Array.from(
                        document.querySelectorAll(selector)
                    ).filter(visible).map(el => el.innerText || '').join('；');
                    return {
                        loading: Array.from(document.querySelectorAll(
                            '.el-skeleton, .el-loading-mask'
                        )).some(visible),
                        success: /操作成功|保存成功|存为草稿成功/.test(
                            messages('.el-message--success')
                        ),
                        error: messages('.el-message--error')
                    };
                """)
                if status['error']:
                    raise ElementOperationError(f"官网提示：{status['error']}")
                save_succeeded = save_succeeded or status['success'] is True
                if not save_succeeded:
                    reason = "未检测到保存成功提示"
                elif status['loading']:
                    reason = "加载遮罩或骨架屏未消失"
                else:
                    # 刷新可能替换旧 DOM；每轮重新定位，滚动后再判断是否被遮挡。
                    button = self.dom._find(
                        selectors.ATTACH_BUTTON, name="查看预览按钮",
                        timeout=0, required=False,
                    )
                    if button:
                        button.scroll.to_see()
                    if button and button.states.is_clickable and not button.states.is_covered:
                        if ready_since is None:
                            ready_since = time.monotonic()
                        # 避免保存成功与下一轮表单加载之间的短暂空隙。
                        if time.monotonic() - ready_since >= 1:
                            return button
                        time.sleep(0.2)
                        continue
                    reason = "预览件按钮不存在、不可点击或被遮挡"
            except BaseError:
                # 路由切换期间可能丢失 JS 上下文或元素，本轮不判定就绪。
                reason = "页面切换中，暂时无法读取页面或预览件按钮"
            ready_since = None
            time.sleep(0.2)
        stage = "保存后页面未就绪" if after_save else "预览件页面未就绪"
        raise ElementOperationError(f"{stage}：等待={timeout}s；{reason}")

    def download_draft(self: "SnlwySiTask", *, after_save: bool = False) -> None:
        """下载草稿件。"""
        download_preview_btn = self._wait_draft_ready(after_save=after_save)
        file_path = self.dom.click_to_download(
            download_preview_btn,
            rename=self._build_draft_file_stem(),
            name="下载草稿件",
        )
        self.attachments.append(file_path)

