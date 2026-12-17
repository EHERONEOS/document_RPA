# RPA 日志系统调用说明

本文按当前 Agent 的 Python 代码说明调用方式。要给船司流程加日志，先看第 1 节。要查某一单，先看第 2 节的输出条件和第 7 节的排查表。远端接口部分只描述本仓库发出的请求，服务端存储和查询由另一个仓库 document_RPA_server 负责。

## 1. 在业务代码里写日志

### 任务类和使用任务实例的 Action

[BaseRpaTask](app/core/task/base_task.py) 初始化时已经执行了 `self.logger = Logger()`。已有 `self.logger` 的方法直接调用即可，例如 [MSCGW 的页面导航](app/spider/MSCGW/actions/si_navigation.py) 在搜索和选中选项时分别记录日志。

```python
def check_container_count(self, expected, actual):
    self.logger.info(f"核对箱量 expected={expected} actual={actual}")
    if actual != expected:
        raise ValueError(f"箱量不一致 expected={expected} actual={actual}")
    self.logger.success("箱量核对通过")
```

这里抛出的异常如果一路传给 `BaseRpaTask.run()`，基类会记 ERROR 并处理失败。**单独调用 `error()` 不会中断流程，`success()` 也不会把任务标为成功。** 若某一步允许继续，记录 WARN 并明确后续行为，例如 `self.logger.warn("未找到可选备注栏，继续填写箱货信息")`。

### 独立函数和工具模块

[浏览器管理](app/core/browser/manager.py) 和 [页面 HTTP 工具](app/core/page/http.py) 直接导入函数。对象和函数最终都调用 [logger.py](app/core/logging/logger.py) 的模块级 `log()`，共享调用时所在的日志上下文。无需把任务的 Logger 对象逐层传给工具函数。

```python
from app.core.logging.logger import error, info, log, success, warn

def report_rows(count):
    log(f"页面返回行数 count={count}", level="DEBUG")
    if count == 0:
        warn("列表为空，准备重新查询")
        return
    info(f"开始处理 {count} 行")
```

| 模块函数 | 对象方法 | 级别 |
| --- | --- | --- |
| `log(msg)` 或 `info(msg)` | `self.logger.info(msg)` | INFO |
| `success(msg)` | `self.logger.success(msg)` | SUCCESS |
| `warn(msg)` | `self.logger.warn(msg)` | WARN |
| `error(msg)` | `self.logger.error(msg)` | ERROR |
| `log(msg, level="DEBUG")` | `self.logger.log(msg, level="DEBUG")` | DEBUG |

- 消息先用 f-string 拼好。这里没有标准库的 `logger.info("count=%s", count)` 格式化能力，也没有 `debug()`、`warning()`、`exception()` 或 `exc_info=True`。需要堆栈时，在 except 内用 `traceback.format_exc()` 获取并检查敏感内容后再记录。
- 级别会转为大写。自定义 `log()` 不按阈值过滤，DEBUG 也会打印、写文件并在符合条件时上报。避免写入密码、Cookie、令牌、完整报文和带签名的链接，代码不会自动脱敏。
- `print()`、Python 标准库 logging 和框架日志不会自动进入这条调用链。[nb_log_config.py](nb_log_config.py) 中的 INFO 过滤、root.log 和 root.error.log 属于另一套配置。

## 2. 一条日志写到哪里

```text
self.logger.info(msg) / info(msg) / log(msg)
  └─ logger.log()
       ├─ print(..., flush=True)           当前线程打印到 stdout
       ├─ _write_job_file()                有文件绑定时同步追加
       └─ _report_to_log_service()
            └─ log_session.report_log()    有 executionId 时分配 seq
                 └─ client.enqueue()       放入进程内队列
                      └─ _worker() → _send_batch() → POST /api/v1/logs/batch
```

| 运行场景（默认入口） | 控制台 | 按单号写文件 | 远程明细 |
| --- | --- | --- | --- |
| [local_runner](app/dev/local_runner.py) 本地调试 | 有 | 不自动绑定 | 无 |
| 消费者命中 TEST 过滤 | 打印“测试单忽略处理” | 不为该单绑定 | 无 |
| 正常消费，远程开关关闭 | 有 | 有 jobNo 或 blNo 时写 | 无 |
| 正常消费，创建执行记录成功 | 有 | 有 jobNo 或 blNo 时写 | 有 |
| 正常消费，仅有 bookingNo 或 shippingNo | 有 | 无 | 创建成功后可上报 |

控制台和文件中的一行示意如下，行号以实际调用位置为准。

```text
[2026-12-15 10:20:30] [app/spider/MSCGW/actions/si_navigation.py] [select_option:231] [INFO] 选择港口: 示例港
```

`_caller()` 跳过 logger.py 自身的栈帧，取第一个外部调用位置。再包一层自定义函数时，显示的就是包装函数的位置。路径优先相对于进程工作目录，目录外仅显示文件名。终端支持颜色或设置了 PYCHARM_HOSTED 时级别带颜色，文件会去掉 ANSI 色码。远程发送原始消息和独立的源码位置字段，不包含这整行前缀或函数名。

### 本地文件如何定位

[消费者](app/queue/consumer.py) 从 `task.content` 依次取首个非空的 `jobNo`、`blNo`，从 `task.rpaTaskTopic` 取去首尾空白并转大写的队列名。目录相对于**启动进程时的工作目录**。例如队列为 `fht_mscgw_si`、单号为 `ABC/123` 时，可能得到

```text
runtime/logs/FHT_MSCGW_SI/ABC_123_2026-12-15 10-20-30.log
```

- 队列名和单号仅保留英文字母、数字、下划线、短横线。其他连续字符替换为一个下划线，去掉首尾下划线，清洗后为空则用 unknown。手动绑定时省略队列名会直接写到 runtime/logs 下。
- 绑定时创建目录并选定路径，实际写第一条日志时才创建文件。每条以 UTF-8 追加。重复消费从同目录按 `<安全单号>_*.log` 匹配，取文件名字典序最后一个，时间戳不代表最近一次执行时间。
- 这套实现没有自动轮转。清洗后同名或单号前缀匹配时可能共用文件，例如 ABC 也能匹配 ABC_123 的文件。排查时结合日志时间和消息 ID。
- 文件绑定保存在 `threading.local()`，远程会话保存在 `ContextVar`。自行启动线程时不要假设两者会一起传过去。仅把 `self.logger` 传给新线程不会建立文件绑定。

## 3. 从队列消息到任务结束

| 顺序 | 调用位置 | 对日志的影响 |
| --- | --- | --- |
| 1 | [create_queue_consumer → consume → handle_message](app/queue/consumer.py) | 装饰器 skip_test_job 检查 jobNo、blNo、bookingNo、shippingNo。任一值包含 TEST（不区分大小写）就提前返回 False。 |
| 2 | set_job_log_context → [build_task_context](app/queue/message.py) | 先绑定本地路径，再解析消息。缺少必填字段导致解析失败时，远程会话尚未开始。 |
| 3 | [execution_log_session](app/core/logging/log_session.py) | queue 模式且开关开启时绑定上下文，同步请求创建 RUNNING 记录，保存返回的 executionId。 |
| 4 | acquire_slot → [dispatch_context](app/core/task/dispatcher.py) | 获取账号槽位，按队列路由到船司处理器。会话覆盖等待槽位和业务执行。 |
| 5 | [BaseRpaTask.run](app/core/task/base_task.py) | 依次处理通知、浏览器、登录、录屏和业务。业务正常返回时设置成功，捕获异常时记录错误并保存 remark。 |
| 6 | run 的 finally | 收集或丢弃过程文件，调用 self.logger.finish_execution，再按配置发布任务结果，最后仍可写日志。 |
| 7 | handle_message 的 finally 与会话退出 | 分发结束后清除文件绑定、释放槽位。异常逃出会话时尝试补报 FAILED 并重新抛出，最终恢复原 ContextVar。 |

**终态与业务结果回传是两次独立操作。** 日志会话先将 `finished` 设为 True，再请求终态，同一会话后续调用会跳过。因此结果发布失败时，可能已经上报 SUCCESS，随后又出现“任务结果回传失败”的 ERROR。明细上报不检查 finished，后台批次也可能晚于终态到达。

异常兜底只在异常逃出会话时执行。自定义处理器如果正常返回却绕过基类的 finish，退出 with 不会自动补报。另一个边界是消费者的文件清理只包住分发阶段，消息解析或获取槽位提前失败可能遗留线程绑定。空单号调用 set_job_log_context 会直接返回，不能用它清除旧绑定。

## 4. 远程上报如何配置

[环境初始化](app/config/__init__.py) 读取根目录 .env（不覆盖已有环境变量），默认还会加载 Nacos。日志模块直接读取进程环境变量。以下为示例，地址和令牌需按实际环境配置。

```dotenv
RPA_LOG_SERVICE_ENABLED=true
RPA_LOG_SERVICE_URL=http://127.0.0.1:8766
RPA_LOG_SERVICE_TOKEN=
RPA_LOG_DEVICE_NAME=DEV_01
```

- 开关未设置时关闭。去空白并转小写后，只有 1、true、yes、on 开启。运行模式必须是 queue。本地入口直接分发，设置开关也不会创建会话。
- URL 填服务根地址，客户端拼接接口路径。令牌非空时加 `Authorization: Bearer <token>`。设备名依次取 RPA_LOG_DEVICE_NAME、QUEUE_CONTROL_DEVICE_ID、主机名。
- [LogReportClient](app/core/logging/report_client.py) 是进程级单例，首次构造时根据开关和 URL 决定是否启动工作线程。修改配置后建议重启消费者。
- **仅开启开关却留空 URL** 时，客户端不会启动工作线程，但 create_execution 仍调用 _post，可能出现 URL 无效的 WARN。要停用上报，直接关闭开关。

## 5. 三个 HTTP 请求如何关联

三个接口都用 POST JSON，客户端检查 HTTP 状态和响应体的 `code == 0`，读取 `data`。创建和结束在调用线程同步执行，只有普通日志明细走后台批量发送。请求使用 requests 的 `timeout=5`，服务慢时创建和结束可能延迟。

### 5.1 创建执行记录 · /api/v1/executions

`build_log_context()` 从 TaskContext 取值，`_create_payload()` 组装请求。下面三个请求使用同一组虚构数据。

```json
{
  "rpaMessageId": "MSG-001", "jobId": "ABC/123", "queueName": "FHT_MSCGW_SI",
  "deviceName": "DEV_01", "taskId": "101", "startedAt": "2026-12-15 10:20:00",
  "customerCode": "FHT", "carrierCode": "MSCGW", "businessCode": "SI"
}
```

rpaMessageId 来自消息的 rpaMessageId，taskId 来自消息的 id。远程 jobId 依次取 content 中的 jobNo、blNo、bookingNo、shippingNo，均为空时传空字符串。**后续请求使用服务端返回的 data.executionId**，例如 9001。它与业务单号、消息 ID、任务 ID 各有用途。

### 5.2 发送明细 · /api/v1/logs/batch

```json
{
  "executionId": 9001,
  "logs": [
    {
      "seq": 1, "level": "INFO", "message": "选择港口: 示例港",
      "sourceFile": "app/spider/MSCGW/actions/si_navigation.py",
      "sourceLine": 231, "logTime": "2026-12-15 10:20:30.125"
    }
  ]
}
```

每次会话从 1 开始加锁递增 seq。进程共用容量 20000 的内存队列。后台线程取到首条后，收满 50 条或等待约 1 秒即按 executionId 分组，每组发一次请求。因此单个请求可能少于 50 条。队列满时丢弃本次明细，首次及累计每 100 条打印警告。

### 5.3 上报终态 · /api/v1/executions/finish

```json
{
  "executionId": 9001, "status": "FAILED", "remark": "箱量不一致",
  "failImgObjectName": "example/failure.png",
  "finishedAt": "2026-12-15 10:21:00", "durationSeconds": null,
  "recordFiles": []
}
```

- status 根据 success 布尔值映射为 SUCCESS 或 FAILED。durationSeconds 传 null，留给服务端计算。失败截图传 OSS 对象名，基类仅在启用结果发布时尝试上传错误截图。
- 成功或开启 `upload_record_files_on_failure` 时收集过程文件，否则丢弃。日志接口使用 `self.log_record_files`，与业务结果的 executeRecordFiles 分开。
- `_normalize_record_file()` 补齐 type、mediaType、fileName、url、objectName、remark、storage、fileSize。OSS 成功可用 objectName，上传失败可用 LOCAL 和 remark 记录本地信息。接口传文件描述，不传文件二进制。

## 6. 不启动浏览器，验证本地调用

在项目根目录使用项目虚拟环境执行以下 Python 代码。示例使用临时目录，退出后自动清理，不连接队列或日志服务。

```python
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from app.core.logging.logger import Logger, log, set_job_log_context, clear_job_log_context

original = Path.cwd()
with TemporaryDirectory() as temp:
    try:
        os.chdir(temp)
        path = set_job_log_context("ABC/123", "DEMO_SI")
        Logger().info("开始核对")
        log("核对完成", level="SUCCESS")
        clear_job_log_context()
        log("仅控制台可见")
        content = path.read_text(encoding="utf-8")
        assert "[INFO] 开始核对" in content
        assert "[SUCCESS] 核对完成" in content
        assert "仅控制台可见" not in content
        assert set_job_log_context("ABC/123", "DEMO_SI") == path
        print(path)
    finally:
        clear_job_log_context()
        os.chdir(original)
```

预期看到三条控制台日志和一个文件路径，文件只包含前两条。正常队列业务已由消费者绑定和清理，不要在 Action 内重复绑定或调用 finish。

## 7. 常见问题排查

| 现象 | 优先检查 |
| --- | --- |
| 控制台有日志，找不到文件 | 确认从哪个目录启动、是否走 handle_message、是否有 jobNo 或 blNo、是否切换过线程。检查目录权限，追加时的 OSError 会被忽略，创建目录失败则可能直接抛错。 |
| 文件有记录，远端没有执行记录 | 查运行模式、进程实际配置、创建接口的 WARN 和响应。创建请求失败返回 None 时，后续明细和终态都会跳过。若成功响应的 data 非空却缺少合法 executionId，取值或转整数仍可能抛异常。 |
| 远端有记录，明细缺失 | 先等当前批次发送，再按 executionId 和 seq 查。检查队列已满或上报失败的 WARN。批次失败没有自动重试，正常退出的 atexit.flush 只能尽力清空队列，强制退出可能丢失数据。 |
| 状态停在 RUNNING | 查是否进入基类 finally、进程是否中断、finish 接口是否失败。首次 finish 已标记 finished，失败后同一会话不会再发。 |
| 看到 SUCCESS 后还有 ERROR | 对照时间、源码位置和结果回传日志，区分业务执行完成、终态请求和回传发布。 |
| 明明有异常却没看到完整堆栈 | 基类默认记录异常字符串。需要堆栈时在捕获位置显式记录，避免重复打印敏感信息。 |

上报请求连续失败时，第 1 次及之后每 20 次打印 WARN，成功请求会重置计数。后台线程的警告可能只出现在消费者控制台，排查时也要看进程输出。
