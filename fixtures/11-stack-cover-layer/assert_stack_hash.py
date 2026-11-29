

"""叠挂覆盖裁决 · 一键断言（正例 + 负例）。

对运行中的载界后端执行：
  正例：同目标 /stack/demo 连挂两层再挂第三层 —— 层序稳定、哈希必变、可对拍；
  负例：双真相并行写入、旁路抹胜者、半截叠层 —— 必须 STACK_DRIFT / 回滚，不得静默绿。

用法：
  python3 assert_stack_hash.py            # 默认打 http://127.0.0.1:12200
  接口地址=http://127.0.0.1:12200 python3 assert_stack_hash.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

接口 = os.environ.get("接口地址", "http://127.0.0.1:12200").rstrip("/")
夹具 = Path(__file__).resolve().parent
目标 = "/stack/demo"

通过数 = 0


def 请(方法: str, 路径: str, 体: dict | None = None):
    data = None if 体 is None else json.dumps(体).encode("utf-8")
    req = urllib.request.Request(
        接口 + urllib.parse.quote(路径, safe="/?=&"),
        data=data,
        method=方法,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"raw": raw}


def 断言(条件: bool, 文案: str):
    global 通过数
    if not 条件:
        print(f"✗ {文案}")
        raise SystemExit(1)
    通过数 += 1
    print(f"✓ {文案}")


def 读夹具(相对: str) -> dict:
    return json.loads((夹具 / 相对).read_text(encoding="utf-8"))


def 复算哈希(目标键: str, 行: list[dict]) -> str:
    """独立复算：按 README 规范字节公式对拍（不依赖后端实现）。"""
    字节 = "".join(
        f"{目标键}|{r['层序']}|{r['挂载号']}|{r['源路径']}\n" for r in 行
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(字节).hexdigest()


def 清场(*目标键们: str):
    for t in 目标键们:
        st, _ = 请("POST", "/演示/叠挂/清场", {"目标键": t})
        assert st == 200, f"清场失败 {t}"


def 主():
    print(f"== 叠挂覆盖裁决 一键断言 → {接口}")
    清场(目标, "/stack/demo2", "/叠挂/演示", "/stack/race")

    
    正 = 读夹具("layer_list/正例_三层.json")
    层们 = 正["层"]

    
    st, r = 请("POST", "/stack/push", {
        "目标键": "stack/demo/", "源路径": 层们[0]["源路径"], "挂载号": 层们[0]["挂载号"],
    })
    断言(st == 200 and r["层"]["目标键"] == 目标 and r["层"]["层序"] == "层001",
         "目标键中文路径规范化后再入清单（stack/demo/ → /stack/demo，层001）")

    st, r = 请("POST", "/stack/push", {
        "目标键": 目标, "源路径": 层们[1]["源路径"], "挂载号": 层们[1]["挂载号"],
    })
    断言(st == 200 and r["层"]["层序"] == "层002", "第二层同票入叠（层002）")

    st, v2 = 请("GET", f"/stack/cover{目标}")
    断言(st == 200 and v2["valid"] is True and v2["行数"] == 2,
         "两层时核证绿，list 臂返回数组长度随层数变（=2）")
    断言(v2["内容哈希"] == 正["期望"]["二层时内容哈希"], "两层内容哈希与夹具对拍一致")
    断言(v2["内容哈希"] == v2["账哈希"], "核证哈希与层序账字节可对拍（两层）")

    st, r = 请("POST", "/stack/push", {
        "目标键": 目标, "源路径": 层们[2]["源路径"], "挂载号": 层们[2]["挂载号"],
    })
    断言(st == 200 and r["层"]["层序"] == "层003", "第三层同票入叠（层003）")

    st, v3 = 请("GET", f"/stack/cover{目标}")
    断言(st == 200 and v3["valid"] is True, "三层核证绿")
    断言(v3["行数"] == 3 and v3["层序"] == ["层001", "层002", "层003"],
         "三层按中文层序字段稳定排序返回多行，不少吐不乱序")
    断言(v3["内容哈希"] != v2["内容哈希"], "第三层叠上后哈希必须变")
    断言(v3["内容哈希"] == 正["期望"]["内容哈希"], "三层内容哈希与夹具对拍一致")
    断言(v3["内容哈希"] == 复算哈希(目标, v3["行"]), "脚本独立复算哈希与核证返回一致")
    断言(hashlib.sha256(v3["清单字节"].encode("utf-8")).hexdigest()
         == v3["内容哈希"].removeprefix("sha256:"), "清单字节 sha256 与内容哈希对拍")
    断言(v3["层序世代"] > v2["层序世代"], "层序世代号单调递增")

    
    对 = 读夹具("winner_key/形态对照.json")
    st, w = 请("GET", f"/stack/cover{目标}?形态=winner_key")
    断言(st == 200 and w["形态"] == "winner_key" and w["派生"] is True,
         "winner_key 形态仅派生")
    断言(w["行数"] == 1 and w["行"][0]["挂载号"] == 对["期望"]["顶层挂载号"],
         "winner 臂数组长度恒为 1（只含顶层胜者行）")
    断言(w["内容哈希"] == v3["内容哈希"], "胜者形态哈希与清单真相同源（不得另写真相）")

    
    st, 账 = 请("GET", "/挂载账")
    徽 = {m["挂载号"]: m.get("层徽标", "") for m in 账}
    断言(徽.get("mnt-stack-3") == "胜者·层003", "传播台层徽标同源：顶层=胜者·层003")
    断言(徽.get("mnt-stack-1") == "下层·层001", "层徽标同源：下层=下层·层001")

    
    st, r = 请("POST", "/stack/push", {"目标键": "/stack/demo2", "源路径": "/var/other"})
    断言(st == 200 and r["层"]["层序"] == "层001" and r["账"]["层序世代"] == 1,
         "邻目标层序键独立起算（禁止串用）")
    st, v3b = 请("GET", f"/stack/cover{目标}")
    断言(v3b["内容哈希"] == v3["内容哈希"] and v3b["层序世代"] == v3["层序世代"],
         "邻目标入叠不扰动本目标层序账")

    
    st, r = 请("POST", "/stack/push", {"目标键": "/叠挂/演示", "源路径": "/var/中文"})
    断言(st == 200 and r["层"]["目标键"] == "/叠挂/演示" and r["层"]["层序"] == "层001",
         "中文目标键规范化入清单且层序独立")

    
    st, r = 请("POST", "/stack/pop", {"目标键": 目标})
    断言(st == 200 and r["卸下"]["层序"] == "层003", "卸上层成功（层003）")
    st, v2b = 请("GET", f"/stack/cover{目标}")
    断言(v2b["valid"] is True and v2b["行数"] == 2, "卸顶后核证绿，行数回 2")
    断言(v2b["内容哈希"] == v2["内容哈希"], "卸上层后按选定臂重算哈希（回到两层态）")
    断言(v2b["层序世代"] > v3["层序世代"], "卸顶后层序世代号仍单调递增")

    
    st, 验 = 请("GET", "/载界验")
    段 = {x["目标键"]: x for x in 验.get("叠挂", [])}
    断言(st == 200 and 段.get(目标, {}).get("返回形态", {}).get("行数") == 2,
         "载界验按目标键展示选定臂返回形态")
    断言(验["valid"] is True, "载界验整体绿（无漂移时）")

    
    负双 = 读夹具("winner_key/负例_双真相.json")
    st, r = 请("POST", "/演示/叠挂/注入双真相", {"目标键": 目标})
    断言(st == 200, "故障注入：双真相并写完成")
    st, d = 请("GET", f"/stack/cover{目标}")
    断言(d["valid"] is False and d["错码"] == "STACK_DRIFT",
         "双真相并行写入 → 核证 STACK_DRIFT")
    断言(all(k in d["差异"]["说明"] for k in 负双["期望"]["差异关键词"]),
         "STACK_DRIFT 中文文案进核证差异键（双真相/跨臂双写）")
    st, 验 = 请("GET", "/载界验")
    断言(验["valid"] is False, "双真相时载界验不得静默绿")
    清场(目标)
    st, d = 请("GET", f"/stack/cover{目标}")
    断言(d["valid"] is True, "清场后核证复绿（空叠）")

    
    负抹 = 读夹具("layer_list/负例_抹胜者.json")
    for i, 层 in enumerate(层们[:2]):
        st, _ = 请("POST", "/stack/push", {
            "目标键": 目标, "源路径": 层["源路径"], "挂载号": 层["挂载号"],
        })
        assert st == 200
    st, r = 请("POST", "/演示/叠挂/抹胜者", {"目标键": 目标})
    断言(st == 200, "故障注入：抹胜者完成")
    st, d = 请("GET", f"/stack/cover{目标}")
    断言(d["valid"] is False and d["错码"] == "STACK_DRIFT",
         "抹胜者后再读不得静默绿 → STACK_DRIFT")
    断言(all(k in d["差异"]["说明"] for k in 负抹["期望"]["差异关键词"]),
         "抹胜者差异中文文案进核证差异键（复算/抹胜者）")
    断言(d["差异"]["账哈希"] != d["差异"]["复算哈希"], "账哈希与复算哈希分叉可见")
    清场(目标)

    
    st, r = 请("POST", "/stack/push", {"目标键": 目标, "源路径": "/var/stack/底层"})
    assert st == 200
    st, 前 = 请("GET", f"/stack/cover{目标}")
    st, r = 请("POST", "/演示/叠挂/半截叠层", {"目标键": 目标})
    断言(st == 200 and r["已回滚"] is True, "半截叠层模拟杀进程后整笔回滚")
    st, 后 = 请("GET", f"/stack/cover{目标}")
    断言(后["valid"] is True and 后["层序世代"] == 前["层序世代"]
         and 后["内容哈希"] == 前["内容哈希"] and 后["行数"] == 前["行数"],
         "杀进程后水位回叠前（世代/哈希/行数不变）")
    清场(目标, "/stack/demo2", "/叠挂/演示")

    print(f"== ASSERT STACK HASH OK（{通过数} 项断言全过）")


if __name__ == "__main__":
    sys.exit(主())
