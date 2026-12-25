from pathlib import Path
import time

from app.core.browser.launcher import enable_detached_chromium_launch
from app.core.browser.session_lock import build_browser_profile_name
from app.core.browser.window import browser_pid_from_page, ensure_browser_window_ready
from app.config.settings import Settings
from app.core.browser.options import BrowserOptions
from app.core.browser.port import BrowserPortRegistry
from app.core.logging.logger import log
from app.core.task.errors import BrowserStartError


class BrowserManager:
    """DrissionPage 浏览器管理器。"""

    def __init__(self, settings=None, registry=None, browser_lease=None, account_session_coordinator=None):
        self.settings = settings or Settings.from_env()
        self.registry = registry or BrowserPortRegistry(
            Path(self.settings.browser_user_data_dir) / "port_registry.json",
            self.settings.browser_port_start,
            self.settings.browser_port_end,
        )
        self.page = None
        self.browser = None
        self.browser_lease = browser_lease
        self.account_session_coordinator = account_session_coordinator

    def build_profile_name(self, context):
        """按网站信息 ID 和船司生成固定浏览器标识。"""
        # 与任务执行锁使用同一 profile，确保锁和浏览器一一对应。
        return build_browser_profile_name(context)

    def build_options(self, context, task):
        """构建浏览器启动参数。"""
        if self.browser_lease:
            port = int(self.browser_lease["port"])
            user_data_path = self.browser_lease["user_data_path"]
        else:
            profile_name = self.build_profile_name(context)
            port = self.registry.resolve_port(profile_name)
            user_data_path = str(Path(self.settings.browser_user_data_dir) / profile_name)
        download_path = str(
            Path(self.settings.download_dir)
            / context.queue_name
            / (context.rpa_message_id or "unknown-message")
        )
        return BrowserOptions(
            port=port,
            user_data_path=user_data_path,
            download_path=download_path,
            incognito=bool(getattr(task, "incognito", False)),
            wait_page_load=bool(getattr(task, "wait_page_load", False)),
        )

    def start(self, context, task, *, require_new_proxy=False):
        """启动或接管 DrissionPage 并返回页面对象。"""
        options = self.build_options(context, task)
        Path(options.user_data_path).mkdir(parents=True, exist_ok=True)
        Path(options.download_path).mkdir(parents=True, exist_ok=True)
        try:
            # 新创建的浏览器脱离队列 Worker 的终端进程组和进程树，退出 Worker 时不随之关闭。
            enable_detached_chromium_launch()
            from DrissionPage import ChromiumOptions, Chromium

            co = ChromiumOptions()
            co.set_local_port(options.port)
            co.set_user_data_path(options.user_data_path)
            for argument in options.arguments:
                co.set_argument(argument)
            # 已有进程保留其原代理配置；只在需要启动新进程时获取代理。
            reuse_browser = not BrowserPortRegistry._is_port_available(options.port)
            if require_new_proxy and reuse_browser:
                raise BrowserStartError("旧浏览器端口尚未释放，禁止复用旧代理")
            co.existing_only(reuse_browser)
            proxy = None
            use_proxy = bool(getattr(task, "use_proxy", False))
            if use_proxy and not reuse_browser:
                get_browser_proxy = getattr(task, "get_browser_proxy", None)
                if not callable(get_browser_proxy):
                    raise BrowserStartError("任务已启用代理但未提供 get_browser_proxy 方法")
                try:
                    proxy = get_browser_proxy()
                except Exception as exc:
                    if require_new_proxy:
                        raise BrowserStartError("重新获取代理失败") from exc
                    log(f"获取代理失败，改用直连：{exc}", level="WARNING")
                if require_new_proxy and not proxy:
                    raise BrowserStartError("重新获取代理失败：代理池未返回可用代理")
                co.remove_argument("--proxy-server")
                co.remove_argument("--no-proxy-server")
                if proxy:
                    co.set_proxy(proxy)
                else:
                    co.set_argument("--no-proxy-server")
                    log("未获取到代理，使用直连")
            if options.incognito:
                co.set_argument("--incognito")
            co.set_pref("download.default_directory", options.download_path)
            for key, value in options.prefs.items():
                co.set_pref(key, value)
            if not options.wait_page_load:
                co.set_load_mode("none")
            self.browser = Chromium(co)
            self.page = self.browser.latest_tab
            if require_new_proxy:
                # 恢复后的首页探测也可能失败；先更新租约 PID，确保故障浏览器可被回收。
                self._register_started_browser()
            if reuse_browser:
                log("复用已有浏览器，保留原代理配置，不重新获取代理")
            # 复用时不再获取代理，但原进程可能仍使用上次配置的代理。
            # 对启用代理的任务也检查目标页，失效时统一回退到直连。
            if proxy or (reuse_browser and use_proxy):
                target_url = getattr(task, "index_url", None) or getattr(task, "login_url", None)
                if not target_url:
                    raise BrowserStartError("启用代理的任务需要配置 index_url 或 login_url")
                try:
                    self._check_target_page(target_url)
                except Exception as exc:
                    if require_new_proxy:
                        raise
                    log(f"启用代理的任务访问目标页失败，重启浏览器并直连重试一次：{exc}", level="WARNING")
                    self.browser.quit(timeout=5, force=True)
                    self.browser = None
                    self.page = None
                    co.remove_argument("--proxy-server")
                    co.set_argument("--no-proxy-server")
                    co.existing_only(False)
                    self.browser = Chromium(co)
                    self.page = self.browser.latest_tab
                    self._check_target_page(target_url)
                finally:
                    if self.page is not None and not options.wait_page_load:
                        self.page.set.load_mode.none()
            ensure_browser_window_ready(self.page) # 确保浏览器窗口可见(防止截屏 录屏失败)
            if not require_new_proxy:
                self._register_started_browser()
            log(f"浏览器启动或接管成功 port={options.port} profile={options.user_data_path}")
            return self.page
        except Exception as exc:
            raise BrowserStartError(f"浏览器启动或接管失败：{exc}") from exc

    def _check_target_page(self, url):
        """实际等待首页加载；禁止内置重试，回退只由 start 控制。"""
        self.page.set.load_mode.normal()
        if not self.page.get(url, show_errmsg=True, retry=0, timeout=30):
            raise ConnectionError("目标页访问失败")
        if str(self.page.url).startswith("chrome-error://"):
            raise ConnectionError("目标页进入浏览器网络错误页面")

    def close(self):
        """保留浏览器进程，不主动关闭。"""
        log("任务结束后保留浏览器进程")

    def restart_with_new_proxy(self, context, task):
        """仅关闭当前租约的浏览器；恢复启动不得复用旧进程或回退直连。"""
        if not getattr(task, "use_proxy", False):
            raise BrowserStartError("重新获取代理要求任务启用代理")
        options = self.build_options(context, task)
        if self.browser is None:
            raise BrowserStartError("当前浏览器不存在，无法执行登录网络恢复")
        self.browser.quit(timeout=5, force=True)
        self.browser = None
        self.page = None
        deadline = time.monotonic() + 5
        while not BrowserPortRegistry._is_port_available(options.port):
            if time.monotonic() >= deadline:
                raise BrowserStartError(f"旧浏览器端口 {options.port} 未释放，停止恢复")
            time.sleep(0.1)
        return self.start(context, task, require_new_proxy=True)

    def restart_with_clean_profile(self, context, task):
        """保留实际启动参数，将旧 profile 归档后在原租约端口启动空 profile。"""
        from copy import deepcopy
        from uuid import uuid4
        from DrissionPage import Chromium

        if self.browser is None or self.page is None:
            raise BrowserStartError("当前浏览器不存在，无法重建 profile")
        # 接管浏览器时内存中的 options 不一定包含原进程代理，必须读取实际参数。
        arguments = self._browser_command_line()
        co = deepcopy(self.browser._chromium_options)
        proxy_flags = ("--proxy-", "--no-proxy-server")
        for argument in list(co.arguments):
            if argument.startswith(proxy_flags):
                co.remove_argument(argument.split("=", 1)[0])
        for argument in arguments:
            if argument.startswith(proxy_flags):
                flag, sep, value = argument.partition("=")
                co.set_argument(flag, value if sep else None)
        options = self.build_options(context, task)
        self.browser.quit(timeout=5, force=True)
        self.browser = self.page = None
        deadline = time.monotonic() + 5
        while not BrowserPortRegistry._is_port_available(options.port):
            if time.monotonic() >= deadline:
                raise BrowserStartError("旧浏览器端口未释放，停止重建 profile")
            time.sleep(0.1)
        profile = Path(options.user_data_path)
        if profile.exists():
            profile.rename(profile.with_name(profile.name + ".before-login-" + uuid4().hex))
        profile.mkdir(parents=True, exist_ok=True)
        co.set_local_port(options.port)
        co.set_user_data_path(str(profile))
        co.existing_only(False)
        self.browser = Chromium(co)
        self.page = self.browser.latest_tab
        self._register_started_browser()
        ensure_browser_window_ready(self.page)
        log("已重建干净浏览器 profile，沿用原进程代理参数")
        return self.page

    def _browser_command_line(self):
        """读取实际进程参数，兼容未启用 enable-automation 的接管浏览器。"""
        try:
            return self.page.run_cdp("Browser.getBrowserCommandLine")["arguments"]
        except Exception:
            # CDP 在未启用 --enable-automation 时拒绝返回参数。
            # 不能用接管时的 options 猜测，否则可能丢失现有代理。
            import psutil

            pid = browser_pid_from_page(self.page)
            if pid is None:
                raise BrowserStartError("无法确定浏览器 PID，无法读取实际启动参数")
            try:
                arguments = psutil.Process(pid).cmdline()
            except (psutil.Error, OSError) as exc:
                raise BrowserStartError("无法读取浏览器实际启动参数，停止重建 profile") from exc
            if not arguments:
                raise BrowserStartError("浏览器实际启动参数为空，停止重建 profile")
            return arguments

    def _register_started_browser(self):
        if not self.browser_lease or self.account_session_coordinator is None:
            return
        try:
            self.account_session_coordinator.register_browser_started(
                self.browser_lease["account_key"],
                self.browser_lease["lease_id"],
                browser_pid_from_page(self.page),
            )
        except Exception as exc:
            log(f"登记浏览器进程失败：{exc}", level="ERROR")
