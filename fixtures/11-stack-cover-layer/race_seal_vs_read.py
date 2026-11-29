"""层序封印 · 交错失败闭（真正两线程 / 真后台起服后可跑）。

对撞「再叠」与「读」：一线程持叠锁慢写、一线程并发读；以及两线程同时再叠。
要求：任何交错都不得吐出漂移形态，不得写出半截封印；读与写必有一方失败闭。

用法：
  python3 race_seal_vs_read.py
  接口地址=http://127.0.0.1:12200 python3 race_seal_vs_read.py
"""
from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

接口 = os.environ.get("接口地址", "http://127.0.0.1:12200").rstrip("/")
目标 = "/stack/race-seal"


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


def 错码(体) -> str | None:
    细节 = 体.get("detail") if isinstance(体, dict) else None
    if isinstance(细节, dict):
        return 细节.get("错码")
    return None


def 清场():
    st, _ = 请("POST", "/演示/叠挂/清场", {"目标键": 目标})
    assert st == 200


def 起底():
    st, r = 请("POST", "/stack/push", {"目标键": 目标, "源路径": "/var/race/底"})
    断言(st == 200 and r["封印"]["封印号"], "底一层叠入并落封印")


def 主():
    print(f"== 层序封印 · 交错失败闭 → {接口}")
    清场()
    起底()

    # A 轮：写线程持锁慢写（拥塞），读线程并发撞读口
    print("-- A 轮：再叠慢写 vs 并发读")
    果 = {}

    def 慢写():
        果["写"] = 请("POST", "/stack/push", {
            "目标键": 目标, "源路径": "/var/race/写", "拥塞毫秒": 1200,
        })

    def 并发读():
        for _ in range(8):
            果.setdefault("读", []).append(请("GET", f"/stack/cover{目标}"))

    t0 = threading.Thread(target=慢写)
    t1 = threading.Thread(target=并发读)
    t0.start(); t1.start(); t0.join(); t1.join()

    s写, b写 = 果["写"]
    断言(s写 in (200, 409), f"写线程只许成功或失败闭（实际 {s写}）")
    读们 = 果["读"]
    for s, b in 读们:
        if s == 200:
            断言(b["valid"] is True and b["封印在不在"] is True,
                 "并发读成功时必带封印且形态稳灯（不吐漂移形态）")
        else:
            断言(错码(b) in ("层序封印空", "STACK_DRIFT"),
                 f"并发读失败闭错码合规（实际 {错码(b)}）")
    st, 后 = 请("GET", f"/stack/cover{目标}")
    断言(st == 200 and 后["valid"] is True and 后["形态稳灯"] is True,
         "交错结束后读口复稳，封印与清单一致")

    # B 轮：两线程同时再叠；至少一方成功，成后层序连续、封印在
    print("-- B 轮：两线程同时再叠")
    清场(); 起底()
    栅栏 = threading.Barrier(2)
    果2 = [None, None]

    def 抢(i):
        栅栏.wait()
        果2[i] = 请("POST", "/stack/push", {"目标键": 目标, "源路径": f"/var/race/b{i}"})

    t0 = threading.Thread(target=抢, args=(0,))
    t1 = threading.Thread(target=抢, args=(1,))
    t0.start(); t1.start(); t0.join(); t1.join()
    状态 = sorted(s for s, _ in 果2)
    断言(all(s in (200, 409) for s in 状态), f"双叠只许 200/失败闭（实际 {状态}）")
    成功 = sum(1 for s, _ in 果2 if s == 200)
    断言(成功 >= 1, "至少一方再叠成功")
    st, v = 请("GET", f"/stack/cover{目标}")
    断言(st == 200 and v["valid"] is True, "抢叠后读绿无漂移")
    断言(v["行数"] == 1 + 成功, f"已提交层序行数=1+成功（实际 {v['行数']}）")
    断言(v["层序"] == [f"层{i:03d}" for i in range(1, v["行数"] + 1)],
         "已提交层序连续无跳号")
    断言(v["封印在不在"] is True and v["形态稳灯"] is True, "抢叠后封印在、形态稳灯")

    # C 轮：挖封印后并发读，全部整拒（不吐漂移形态）
    print("-- C 轮：挖封印 vs 并发读（整拒）")
    请("POST", "/演示/叠挂/挖封印", {"目标键": 目标})
    果3 = []

    def 撞读():
        for _ in range(6):
            果3.append(请("GET", f"/stack/cover{目标}"))

    t0 = threading.Thread(target=撞读)
    t1 = threading.Thread(target=撞读)
    t0.start(); t1.start(); t0.join(); t1.join()
    断言(all(s == 409 and 错码(b) == "层序封印空" for s, b in 果3),
         "挖封印后并发读全部整拒『层序封印空』（形态不漂）")

    清场()
    print("== RACE SEAL VS READ OK（交错全失败闭）")


if __name__ == "__main__":
    主()
