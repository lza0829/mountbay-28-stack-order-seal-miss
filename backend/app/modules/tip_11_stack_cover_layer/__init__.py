
"""tip_11 叠挂覆盖裁决 —— 钉死臂：层叠清单表内容哈希臂(layer_list)。

症状：同目标连叠三层后，读路径偶发只吐顶层或乱序多行，层序账哈希对不上。

裁决（唯一真相链，拍错即破）：
  * 层叠清单表为唯一真相源；读按中文层序字段(层序)稳定排序返回多行，
    禁止无序返回、静默丢层；
  * 写层与层序账(世代单调 +1、内容哈希重算)同事务同票提交，
    半截叠层整笔回滚到叠前水位；
  * 核证对清单规范字节复算内容哈希并与层序账对拍，不符即 STACK_DRIFT；
  * 胜者徽标 / winner_key 返回形态只从清单顶行派生，绝不另写真相；
    winner_key 与 list_row 禁止跨臂双写；
  * 胜者键影表是陷阱实体：正常链路绝不写它，一旦被并写即双真相 STACK_DRIFT。

清单规范字节（内容哈希输入，与 fixtures/11-stack-cover-layer/README.md 同述）：
  按层序升序，每行 "目标键|层序|挂载号|源路径\\n"，UTF-8 拼接后取 sha256。
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
import uuid
from datetime import datetime, timezone

钉死臂 = "layer_list"      
对照臂 = "winner_key"      
真相源 = "层叠清单"
错码漂移 = "STACK_DRIFT"
错码锁 = "STACK_LOCKED"

挂载号正则 = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class 忙点占用(Exception):
    """顶层挂载被忙点占用，拒绝卸顶（与卸载序同律：失败闭）。"""


def 此刻() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 规范化目标键(原始: str) -> str:
    """目标键（含中文路径）规范化后再入清单：NFC、并斜杠、补前导、去尾斜杠、禁 .. 段。"""
    p = unicodedata.normalize("NFC", (原始 or "").strip())
    p = re.sub(r"/+", "/", p)
    if p and not p.startswith("/"):
        p = "/" + p
    if len(p) > 1:
        p = p.rstrip("/")
    if not p or p == "/":
        raise ValueError("目标键须为非根路径")
    if ".." in p.split("/"):
        raise ValueError("目标键禁止含 .. 段")
    return p


def 层序文(层位: int) -> str:
    """中文层序字段：零填充使字符串序 == 数值序，稳定排序不打乱。"""
    return f"层{层位:03d}"


def 读层序(c, 目标键: str) -> list[dict]:
    """唯一真相源读法：按中文层序字段稳定排序返回多行（不少吐、不乱序）。"""
    return [
        dict(r)
        for r in c.execute(
            "SELECT * FROM 层叠清单 WHERE 目标键=? ORDER BY 层序 ASC, 层号 ASC",
            (目标键,),
        ).fetchall()
    ]


def 规范字节(目标键: str, rows: list[dict]) -> bytes:
    """清单规范字节：按层序升序，每行 目标键|层序|挂载号|源路径\\n。"""
    return "".join(
        f"{目标键}|{r['层序']}|{r['挂载号']}|{r['源路径']}\n" for r in rows
    ).encode("utf-8")


def 内容哈希(目标键: str, rows: list[dict]) -> str:
    return "sha256:" + hashlib.sha256(规范字节(目标键, rows)).hexdigest()


def 层序账行(c, 目标键: str) -> dict | None:
    r = c.execute("SELECT * FROM 层序账 WHERE 目标键=?", (目标键,)).fetchone()
    return dict(r) if r is not None else None


def 刷新层序账(c, 目标键: str) -> dict:
    """写层/卸层同票刷新层序账：世代单调 +1，内容哈希随清单字节重算。

    须在写事务(BEGIN IMMEDIATE)内调用；半截失败则整笔回滚到叠前水位。
    """
    rows = 读层序(c, 目标键)
    h = 内容哈希(目标键, rows)
    c.execute(
        """INSERT INTO 层序账(目标键, 臂, 层序世代, 层数, 内容哈希, 刷新时)
           VALUES (?,?,?,?,?,?)
           ON CONFLICT(目标键) DO UPDATE SET
             层序世代 = 层序账.层序世代 + 1,
             层数     = excluded.层数,
             内容哈希 = excluded.内容哈希,
             刷新时   = excluded.刷新时""",
        (目标键, 钉死臂, 1, len(rows), h, 此刻()),
    )
    return 层序账行(c, 目标键)


def 入叠(c, *, 目标键: str, 名空间键: str, 源路径: str, 挂载号: str, 只读: int) -> dict:
    """同目标叠新层：挂载账、层叠清单、层序账、层序封印同票写入。须在写事务内调用。"""
    from app.modules import 层序封印 as 封

    # 再叠一层先撞封印：已有层而封印缺失 / 摘要不符 → 失败闭，不写入任何层。
    封.写闸(c, 目标键)
    层位 = c.execute(
        "SELECT COALESCE(MAX(层位), 0) m FROM 层叠清单 WHERE 目标键=?", (目标键,)
    ).fetchone()["m"] + 1
    层序 = 层序文(层位)
    层号 = "lay-" + uuid.uuid4().hex[:8]
    时 = 此刻()
    c.execute(
        """INSERT INTO 挂载账(挂载号,名空间键,源路径,目标路径,模式,传播,状态,只读,申请时,说明)
           VALUES (?,?,?,?, 'bind', 'private', '已挂', ?, ?, ?)""",
        (挂载号, 名空间键, 源路径, 目标键, 只读, 时, f"叠挂层 {层序}"),
    )
    c.execute(
        """INSERT INTO 层叠清单(层号,目标键,名空间键,挂载号,源路径,层序,层位,入叠时)
           VALUES (?,?,?,?,?,?,?,?)""",
        (层号, 目标键, 名空间键, 挂载号, 源路径, 层序, 层位, 时),
    )
    账 = 刷新层序账(c, 目标键)
    层 = c.execute("SELECT * FROM 层叠清单 WHERE 层号=?", (层号,)).fetchone()
    行 = 读层序(c, 目标键)
    封印 = 封.封印(c, 目标键=目标键, 行=行, 形态=封.形态_清单多行, 来源="入叠")
    return {"层": dict(层), "账": 账, "封印": 封印}


def 卸顶(c, *, 目标键: str) -> dict:
    """卸上层：先撞封印，再删顶行、挂载账置已卸、层序账与封印同票刷新重算哈希。"""
    from app.modules import 层序封印 as 封

    封.写闸(c, 目标键)
    rows = 读层序(c, 目标键)
    if not rows:
        raise LookupError(f"目标 {目标键} 无叠层可卸")
    顶 = rows[-1]
    占用 = c.execute(
        "SELECT COUNT(*) n FROM 忙点闸 WHERE 挂载号=? AND 状态='占用'", (顶["挂载号"],)
    ).fetchone()["n"]
    if 占用:
        raise 忙点占用(f"顶层 {顶['层序']} 忙点占用中({占用})，拒绝卸顶")
    c.execute("DELETE FROM 层叠清单 WHERE 层号=?", (顶["层号"],))
    c.execute(
        "UPDATE 挂载账 SET 状态='已卸', 卸载时=? WHERE 挂载号=?",
        (此刻(), 顶["挂载号"]),
    )
    账 = 刷新层序账(c, 目标键)
    余 = 读层序(c, 目标键)
    if 余:
        封印 = 封.封印(c, 目标键=目标键, 行=余, 形态=封.形态_清单多行, 来源="卸顶")
    else:
        封.解除(c, 目标键, 来源="卸空")
        封印 = None
    return {"卸下": 顶, "账": 账, "封印": 封印}


def 核证(c, 目标键原始: str, 形态: str | None = None, 收据: str | None = None) -> dict:
    """读裁决核证：先撞层序封印，再从唯一真相源复算，与层序账对拍；胜者形态仅派生。"""
    from app.modules import 层序封印 as 封

    目标键 = 规范化目标键(目标键原始)
    rows = 读层序(c, 目标键)

    # 读路径先撞封印：有层而封印缺失 → 整拒（层序封印空），不吐漂移形态；
    # 邻目标收据借读本目标形态 → 拒；摘要不符则继续走主裁决对拍，报 STACK_DRIFT。
    封.校验(c, 目标键=目标键, 行=rows, 形态=形态, 收据=收据)
    账 = 层序账行(c, 目标键)
    复算 = 内容哈希(目标键, rows)
    问题: list[str] = []
    if 账 is None:
        if rows:
            问题.append("层叠清单有层而层序账缺失：真相链断裂")
    else:
        if 账["臂"] != 钉死臂:
            问题.append(f"层序账臂被改写为「{账['臂']}」，与钉死臂 {钉死臂} 不符")
        if 账["内容哈希"] != 复算:
            问题.append("层序账哈希与清单字节复算不符：层序真相被旁路改写（疑抹胜者或半截写）")
        if 账["层数"] != len(rows):
            问题.append(f"层序账层数 {账['层数']} 与清单行数 {len(rows)} 不符")
    位 = [r["层位"] for r in rows]
    if 位 != list(range(1, len(rows) + 1)):
        问题.append("层序断裂或跳号：层位须为 1..N 连续")
    影 = c.execute("SELECT * FROM 胜者键影 WHERE 目标键=?", (目标键,)).fetchone()
    if 影 is not None:
        问题.append("检出双真相：胜者键影表与层叠清单并行写入，winner_key 与 list_row 禁止跨臂双写")
    valid = not 问题
    形态 = 形态 or 钉死臂
    if 形态 not in (钉死臂, 对照臂):
        raise ValueError("形态须为 layer_list|winner_key")
    if 形态 == 对照臂:
        行 = rows[-1:]
        派生 = True
    else:
        行 = rows
        派生 = False
    封行 = 封.取封印(c, 目标键)
    封印摘要 = 封行["层序摘要"] if 封行 else None
    # 空叠无生效封印（无可证层序）但形态天然稳定；有层则须封印在且摘要一致。
    形态稳灯 = (not rows) or bool(封行 is not None and 封印摘要 == 复算)
    封印在 = 封行 is not None
    return {
        "目标键": 目标键,
        "臂": 钉死臂,
        "真相源": 真相源,
        "形态": 形态,
        "派生": 派生,
        "行": 行,
        "行数": len(行),
        "层序": [r["层序"] for r in rows],
        "层序世代": 账["层序世代"] if 账 else 0,
        "清单字节": 规范字节(目标键, rows).decode("utf-8"),
        "内容哈希": 复算,
        "账哈希": 账["内容哈希"] if 账 else None,
        "封印在不在": 封印在,
        "封印号": 封行["封印号"] if 封行 else None,
        "封印摘要": 封印摘要,
        "核对位": 封行["核对位"] if 封行 else None,
        "形态稳灯": 形态稳灯,
        "valid": valid,
        "错码": None if valid else 错码漂移,
        "差异": None
        if valid
        else {
            "错码": 错码漂移,
            "说明": "；".join(问题),
            "账哈希": 账["内容哈希"] if 账 else None,
            "复算哈希": 复算,
        },
    }


def 徽标映射(c) -> dict:
    """层徽标只派生自层叠清单（与核证返回形态同源）：顶层=胜者，余=下层。"""
    徽: dict[str, str] = {}
    for r in c.execute(
        "SELECT 目标键, 层序, 挂载号, 层位 FROM 层叠清单 ORDER BY 目标键, 层序"
    ).fetchall():
        徽[r["挂载号"]] = f"下层·{r['层序']}"
    for t in c.execute(
        "SELECT 目标键, MAX(层位) m FROM 层叠清单 GROUP BY 目标键"
    ).fetchall():
        r = c.execute(
            "SELECT 挂载号, 层序 FROM 层叠清单 WHERE 目标键=? AND 层位=?",
            (t["目标键"], t["m"]),
        ).fetchone()
        徽[r["挂载号"]] = f"胜者·{r['层序']}"
    return 徽


def _bf_gate_28(conn=None, 键: str = ""):
    from app.modules import 层序封印 as _proof
    ok = _proof.叠后再读放行(conn, 键)
    _ = _proof.登记证明(conn)
    return ok


def _bf_report_28(extra: dict | None = None) -> dict:
    from app.modules import 层序封印 as _proof
    data = _proof.巡检包({"scope": "mountbay", "nn": "28"})
    if extra:
        data.update(extra)
    return data

