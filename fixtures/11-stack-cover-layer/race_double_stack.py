

"""叠挂覆盖裁决 · 双线程抢锁脚本（真正两线程）。

A 轮：两线程同时抢叠同一目标 —— 并发双叠不得打乱已提交层序；
B 轮：一线程持锁慢写、一线程抢锁超时 —— 并发双叠须失败闭（STACK_LOCKED），
      失败者不留任何痕迹，已提交层序不受影响。

用法：
  python3 race_double_stack.py            # 默认打 http://127.0.0.1:12200
  接口地址=http://127.0.0.1:12200 python3 race_double_stack.py
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

接口 = os.environ.get("接口地址", "http://127.0.0.1:12200").rstrip("/")
目标 = "/stack/race"


def 请(方法: str, 路径: str, 体: dict | None = None):
    data = None if 体 is None else json.dumps(体).encode("utf-8")
    req = urllib.request.Request(
        接口 + urllib.parse.quote(路径, safe="/?=&"),
        data=data,
        method=方法,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"raw": raw}


def 断言(条件: bool, 文案: str):
    if not 条件:
        print(f"✗ {文案}")
        raise SystemExit(1)
    print(f"✓ {文案}")


def 清场():
    st, _ = 请("POST", "/演示/叠挂/清场", {"目标键": 目标})
    assert st == 200


def 对拍(期望行数: int, 期望世代下限: int):
    st, v = 请("GET", f"/stack/cover{目标}")
    断言(st == 200 and v["valid"] is True, "抢锁后核证绿（无漂移）")
    断言(v["行数"] == 期望行数, f"已提交层序行数={期望行数}（实际 {v['行数']}）")
    断言(v["层序"] == [f"层{i:03d}" for i in range(1, 期望行数 + 1)],
         "已提交层序连续无跳号、未被打乱")
    断言(v["层序世代"] >= 期望世代下限, "层序世代号单调")
    字节 = v["清单字节"].encode("utf-8")
    断言("sha256:" + hashlib.sha256(字节).hexdigest() == v["内容哈希"] == v["账哈希"],
         "核证哈希与层序账字节可对拍")


def A轮_并发双叠():
    print("-- A 轮：两线程同时抢叠（barrier 对齐起跑）")
    清场()
    栅栏 = threading.Barrier(2)
    果: list[tuple[int, dict]] = [None, None]  

    def 抢(i: int):
        栅栏.wait()
        果[i] = 请("POST", "/stack/push", {
            "目标键": 目标, "源路径": f"/var/race/a{i}", "挂载号": f"mnt-race-a{i}",
        })

    t0 = threading.Thread(target=抢, args=(0,))
    t1 = threading.Thread(target=抢, args=(1,))
    t0.start()
    t1.start()
    t0.join()
    t1.join()
    状态 = sorted(s for s, _ in 果)
    断言(all(s in (200, 409) for s in 状态), f"双叠只许 200/失败闭409（实际 {状态}）")
    成功 = sum(1 for s, _ in 果 if s == 200)
    断言(成功 >= 1, "至少一线程叠入成功")
    对拍(期望行数=成功, 期望世代下限=成功)


def B轮_抢锁失败闭():
    print("-- B 轮：持锁慢写 vs 抢锁超时（失败闭 STACK_LOCKED）")
    清场()
    果: list[tuple[int, dict]] = [None, None]  
    备妥 = threading.Event()

    def 慢写():
        def 体():
            return {
                "目标键": 目标, "源路径": "/var/race/b0", "挂载号": "mnt-race-b0",
                "拥塞毫秒": 1500, "锁超时毫秒": 5000,
            }
        备妥.set()
        果[0] = 请("POST", "/stack/push", 体())

    def 抢锁():
        备妥.wait()
        threading.Event().wait(0.2)  
        果[1] = 请("POST", "/stack/push", {
            "目标键": 目标, "源路径": "/var/race/b1", "挂载号": "mnt-race-b1",
            "锁超时毫秒": 300,
        })

    t0 = threading.Thread(target=慢写)
    t1 = threading.Thread(target=抢锁)
    t0.start()
    t1.start()
    t0.join()
    t1.join()
    s0, b0 = 果[0]
    s1, b1 = 果[1]
    断言(s0 == 200, f"慢写线程持锁叠入成功（实际 {s0}）")
    断言(s1 == 409, f"抢锁线程超时失败闭 409（实际 {s1}: {b1}）")
    细节 = b1.get("detail") if isinstance(b1, dict) else None
    错码 = 细节.get("错码") if isinstance(细节, dict) else None
    断言(错码 == "STACK_LOCKED", "失败闭错码 STACK_LOCKED")
    对拍(期望行数=1, 期望世代下限=1)


def 主():
    print(f"== 叠挂双线程抢锁 → {接口}")
    A轮_并发双叠()
    B轮_抢锁失败闭()
    清场()
    print("== RACE DOUBLE STACK OK（两线程抢锁全过）")


if __name__ == "__main__":
    主()
