
# -*- coding: utf-8 -*-
from copy import deepcopy
import random
from wise_utils.db import get_redis_client
from app.config.nacos_config import REDIS_CONFIG

# 通过index创建对应的redis_db
def get_redis_db_client(db_index=15):
    redis_config_new = deepcopy(REDIS_CONFIG)
    redis_config_new['db'] = db_index
    return get_redis_client(redis_config_new)


def get_redis_proxy(proxy: str):
    redis_config_new = deepcopy(REDIS_CONFIG)
    redis_config_new['db'] = 8
    return get_redis_client(redis_config_new)


class RedisProxy:
    def __init__(self):
        redis_config_new = deepcopy(REDIS_CONFIG)
        redis_config_new['db'] = 8
        self.proxy_client = get_redis_client(redis_config_new)

    def get_proxy(self, nation: str=None):
        """
        获取代理。
        """
        if not nation:
            nation = random.choice(['HK', 'JP', 'TW', 'SG'])
        redis_key = f"byg240:{nation}:*"
        proxyList = self.proxy_client.keys(redis_key)
        if not proxyList:
            return None
        proxy_string = random.choice(proxyList)
        proxyData = self.proxy_client.get(name=proxy_string)
        if not proxyData:
            return None
        if isinstance(proxyData, bytes):
            proxyData = proxyData.decode("utf-8")
        return f"http://{proxyData}"


if __name__ == "__main__":
    proxy = RedisProxy()
    print(proxy.get_proxy())
