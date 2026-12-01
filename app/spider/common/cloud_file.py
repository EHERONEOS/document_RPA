"""下载下发的云端附件。"""

from pathlib import Path

import requests

from app.core.task.errors import BusinessError

_FILE_URL_API = "http://fec.cgofish.com/v1/file/url"


def download_cloud_file(item: dict, local_path: Path) -> Path:
    """通过 objectName 获取临时地址，并保存到指定路径。"""
    filename = local_path.name
    object_name = item.get("objectName")
    if not isinstance(object_name, str) or not object_name.strip():
        raise BusinessError(f"{filename}缺少 objectName")
    response = requests.get(_FILE_URL_API, params={"objectName": object_name}, timeout=30)
    if response.status_code != 200:
        raise BusinessError(f"{filename}获取下载地址失败：HTTP {response.status_code}")
    payload = response.json()
    if payload.get("code") != 200:
        raise BusinessError(f"{filename}获取下载地址失败：{payload.get('message')}")
    url = str((payload.get("data") or {}).get("url") or "").strip()
    if not url:
        raise BusinessError(f"{filename}获取下载地址失败：响应没有 url")
    file_response = requests.get(url, timeout=60)
    if file_response.status_code != 200 or not file_response.content:
        raise BusinessError(f"{filename}下载失败：HTTP {file_response.status_code}")
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(file_response.content)
    return local_path
