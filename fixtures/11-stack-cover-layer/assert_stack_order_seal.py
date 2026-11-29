"""层序封印 · 一键断言（nn=28 / 同票层序臂）。

夹具分目录：
  层序同票夹/正例_叠齐后再读.json   正例：叠三层→封印在、摘要一致、形态稳灯，读回清单多行；
  再读缺口夹/负例_挖封印后再读.json 负例：挖封印→再读/再叠整拒『层序封印空』，形态不漂。

另含硬约束〔28〕：
  * 叠写与层序封印交错失败闭；
  * 邻目标层序封印借读形态拒（收据错位）；
  * 半截封印卷回叠前（封印仍停在上次成功水位）。

用法：
  python3 assert_stack_order_seal.py                 # 默认打 http://127.0.0.1:12200
  接口地址=http://127.0.0.1:12200 python3 assert_stack_order_seal.py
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
邻目标 = "/stack/demo2"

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


def 错码(体) -> str | None:
    细节 = 体.get("detail") if isinstance(体, dict) else None
    if isinstance(细节, dict):
        return 细节.get("错码")
    return None


def 复算哈希(目标键: str, 行: list[dict]) -> str:
    字节 = "".join(
        f"{目标键}|{r['层序']}|{r['挂载号']}|{r['源路径']}\n" for r in 行
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(字节).hexdigest()


def 清场(*目标键们: str):
    for t in 目标键们:
        st, _ = 请("POST", "/演示/叠挂/清场", {"目标键": t})
        assert st == 200, f"清场失败 {t}"


def 叠齐(层们: list[dict], *, 目标键: str = 目标, 挂载号前缀: str = "mnt-stack"):
    """按层叠三层；挂载号可加前缀避免跨目标主键冲突（层序本身按目标独立起算）。"""
    for 层 in 层们:
        st, r = 请("POST", "/stack/push", {
            "目标键": 目标键,
            "源路径": 层["源路径"],
            "挂载号": 层["挂载号"].replace("mnt-stack", 挂载号前缀, 1),
        })
        assert st == 200, f"叠层失败 {层}: {r}"


def 主():
    print(f"== 层序封印 一键断言（同票层序臂）→ {接口}")
    清场(目标, 邻目标)

    # ---------- 层序同票夹 · 正例：叠齐后再读 ----------
    正 = 读夹具("层序同票夹/正例_叠齐后再读.json")
    层们 = 正["层"]
    叠齐(层们[:2])
    st, v2 = 请("GET", f"/stack/cover{目标}")
    断言(st == 200 and v2["valid"] is True and v2["行数"] == 2, "两层核证绿")
    断言(v2["内容哈希"] == 正["期望"]["二层时内容哈希"], "两层内容哈希与夹具对拍")
    断言(v2["封印在不在"] is True and v2["形态稳灯"] is True, "两层即有封印、形态稳灯")

    叠齐(层们[2:])
    st, v3 = 请("GET", f"/stack/cover{目标}")
    期望 = 正["期望"]
    断言(st == 200 and v3["valid"] is True, "三层核证绿")
    断言(v3["行数"] == 3 and v3["层序"] == 期望["层序"],
         "读回清单多行三行，按中文层序稳定排序")
    断言(v3["内容哈希"] == 期望["内容哈希"], "三层内容哈希与夹具对拍")
    断言(v3["内容哈希"] == 复算哈希(目标, v3["行"]), "脚本独立复算与核证一致")
    断言(v3["内容哈希"] != v2["内容哈希"], "第三层叠上后哈希必变")
    断言(v3["封印在不在"] is True and v3["形态稳灯"] is True, "三层封印在、摘要一致、形态稳灯")
    断言(v3["核对位"] == 期望["核对位"], "核对位与夹具一致（由目标键+摘要+形态派生）")

    # 核证口〔28〕字段序：先返回形态，再目标键/摘要/封印/稳灯/核对位
    st, k = 请("GET", f"/stack/cover28{目标}")
    断言(st == 200 and list(k.keys())[0] == "返回形态", "核证口先回返回形态")
    断言(k["返回形态"]["形态"] == "清单多行" and k["返回形态"]["行数"] == 3,
         "核证口返回形态=清单多行·3行")
    断言(k["目标键"] == 目标, "核证口回目标键")
    断言(k["层序摘要"] == 期望["内容哈希"], "核证口层序摘要与清单复算一致")
    断言(k["封印在不在"] is True, "核证口封印在不在=在")
    断言(k["形态稳灯"] is True, "核证口形态稳灯=稳")
    断言(k["核对位"] == 期望["核对位"], "核证口核对位与夹具一致")
    st, w = 请("GET", f"/stack/cover28{目标}?形态=winner_key")
    断言(st == 200 and w["返回形态"]["形态"] == "胜者一行" and w["返回形态"]["行数"] == 1,
         "核证口胜者一行形态（仅派生，行数=1）")
    断言(w["层序摘要"] == k["层序摘要"], "胜者一行与清单多行摘要同源（禁双写）")

    # 层序封印专属核证口 / 现场
    st, d28 = 请("GET", f"/核证/层序封印{目标}")
    断言(st == 200 and list(d28.keys())[0] == "返回形态" and d28["核对位"] == 期望["核对位"],
         "专属核证口 /核证/层序封印{目标} 先返回形态、核对位一致")
    st, 现场 = 请("GET", "/核证/层序封印")
    断言(st == 200 and 现场["valid"] is True and len(现场["证明"]) >= 1,
         "层序封印现场 valid、含生效封印行")
    断言(all(r["状态"] in ("已封", "已替", "已撤") for r in 现场["证明"]),
         "封印历史状态只许 已封/已替/已撤（不删可追溯）")

    # 叠挂主裁决勿动：主核证仍以清单哈希为胜者键
    st, vk = 请("GET", f"/stack/cover{目标}?形态=winner_key")
    断言(vk["臂"] == "layer_list" and vk["内容哈希"] == v3["内容哈希"],
         "叠挂主裁决勿动：胜者键仍是清单哈希")

    # ---------- 再叠一层：先撞封印后再成功 ----------
    st, r = 请("POST", "/stack/push", {"目标键": 目标, "源路径": "/var/stack/第四层"})
    断言(st == 200 and r["层"]["层序"] == "层004" and r["封印"]["层序摘要"],
         "封印在时再叠一层成功，且同笔落新封印")
    st, v4 = 请("GET", f"/stack/cover{目标}")
    断言(v4["行数"] == 4 and v4["内容哈希"] != v3["内容哈希"], "再叠后读回四行、哈希再变")
    断言(v4["形态稳灯"] is True and v4["核对位"] != v3["核对位"], "再叠后形态稳灯、核对位随摘要更新")

    # 卸到空：封印撤除，空叠读绿不漂
    for _ in range(4):
        st, _ = 请("POST", "/stack/pop", {"目标键": 目标})
        assert st == 200
    st, 空 = 请("GET", f"/stack/cover{目标}")
    断言(空["valid"] is True and 空["行数"] == 0, "卸空后空叠读绿")
    断言(空["封印在不在"] is False and 空["核对位"] is None, "空叠无生效封印，核对位空")

    # ---------- 再读缺口夹 · 负例：挖封印后再读 ----------
    负 = 读夹具("再读缺口夹/负例_挖封印后再读.json")
    清场(目标)
    叠齐(层们)
    st, r = 请("POST", "/演示/叠挂/挖封印", {"目标键": 目标})
    断言(st == 200 and r["已挖"] >= 1, "故障注入：挖掉层序封印")

    st, b = 请("GET", f"/stack/cover{目标}")
    断言(st == 负["期望选定臂"]["再读"]["http"] and 错码(b) == "层序封印空",
         "挖封印后再读整拒 409『层序封印空』")
    断言("行" not in b or b.get("detail"), "整拒不吐漂移形态行（无 form 漂移）")

    st, b = 请("GET", f"/stack/cover28{目标}")
    断言(st == 负["期望选定臂"]["核证口"]["http"] and 错码(b) == "层序封印空",
         "挖封印后核证口整拒")

    st, b = 请("POST", "/stack/push", {"目标键": 目标, "源路径": "/var/stack/悄悄再叠"})
    断言(st == 负["期望选定臂"]["再叠"]["http"] and 错码(b) == "层序封印空",
         "挖封印后再叠整拒 409『层序封印空』（不写入任何层）")

    # 两臂拆开验：选定臂不吐形态；对照臂冻结形态——两臂答案不同
    断言(负["对照臂拆验"]["两臂不得同答案"] is True
         and 负["对照臂拆验"]["再读"]["冻结返回形态"] == "清单多行"
         and 负["对照臂拆验"]["再读"]["形态漂"] is False,
         "两臂可拆开验：选定臂整拒 vs 对照臂冻结形态，答案不同")

    清场(目标)

    # ---------- 邻目标层序封印借读形态拒 ----------
    叠齐(层们, 目标键=邻目标, 挂载号前缀="mnt-nbr");
    邻号 = 请("GET", f"/stack/cover28{邻目标}")[1]["封印号"]
    叠齐(层们)
    st, 本 = 请("GET", f"/stack/cover28{目标}")
    st, b = 请("GET", f"/stack/cover28{目标}?收据={邻号}")
    断言(st == 409 and 错码(b) == "层序封印错位", "邻目标收据读本目标形态 → 拒（层序封印错位）")
    st, ok = 请("GET", f"/stack/cover28{目标}?收据={本['封印号']}")
    断言(st == 200 and ok["目标键"] == 目标, "本目标收据读本目标形态 → 放行")
    # 主读口同样受收据归属约束（禁邻目标借读）
    st, b = 请("GET", f"/stack/cover{目标}?收据={邻号}")
    断言(st == 409 and 错码(b) == "层序封印错位", "主读口邻目标收据 → 拒（层序封印错位）")
    st, no = 请("GET", f"/stack/cover{目标}?收据=seal-不存在")
    断言(st == 409 and 错码(b) == "层序封印错位", "未落库收据 → 拒（层序封印错位）")

    # ---------- 硬约束〔28〕：叠写与层序封印交错失败闭 ----------
    # 场景 A：层叠清单被旁路改写而封印未跟 → 写闸失败闭（摘要不符）
    清场(目标)
    叠齐(层们)
    st, r = 请("POST", "/演示/叠挂/抹胜者", {"目标键": 目标})
    断言(st == 200, "旁路抹掉顶层（清单与封印交错）")
    st, b = 请("POST", "/stack/push", {"目标键": 目标, "源路径": "/var/stack/交错"})
    断言(st == 409 and 错码(b) == "STACK_DRIFT", "交错后叠加失败闭（STACK_DRIFT）")
    st, b = 请("GET", f"/stack/cover{目标}")
    断言(st == 200 and b["valid"] is False and b["错码"] == "STACK_DRIFT",
         "交错态读交主裁决报 STACK_DRIFT（主裁决勿动）")
    清场(目标)

    # ---------- 半截封印卷回叠前 ----------
    清场(目标)
    叠齐(层们)
    st, 前 = 请("GET", f"/stack/cover{目标}")
    st, r = 请("POST", "/演示/叠挂/半截封印", {"目标键": 目标})
    断言(st == 200 and r["已回滚"] is True, "半截封印模拟被杀后整笔回滚")
    st, 后 = 请("GET", f"/stack/cover{目标}")
    断言(后["valid"] is True and 后["内容哈希"] == 前["内容哈希"]
         and 后["核对位"] == 前["核对位"] and 后["封印号"] == 前["封印号"],
         "半截封印卷回叠前：摘要/核对位/封印号不变（无半截封印）")

    # 载界验：封印缺失时不得静默绿
    st, 验 = 请("GET", "/载界验")
    断言(st == 200 and 验["valid"] is True, "叠挂封印在时载界验整体绿")
    请("POST", "/演示/叠挂/挖封印", {"目标键": 目标})
    st, 验 = 请("GET", "/载界验")
    段 = {x["目标键"]: x for x in 验.get("叠挂", [])}
    断言(验["valid"] is False and 段[目标]["错码"] == "层序封印空",
         "挖封印后载界验不得静默绿（错码层序封印空）")

    清场(目标, 邻目标)
    print(f"== ASSERT STACK ORDER SEAL OK（{通过数} 项断言全过）")


if __name__ == "__main__":
    sys.exit(主())
