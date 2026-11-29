"""层序封印 —— 叠挂成功后的层序证明唯一收口处（nn=28, kind=stack-order）。

选定臂：同票层序臂（拍板）。
  * 叠层成功时，与层叠清单 / 层序账在同一个 BEGIN IMMEDIATE 写事务里（同笔），
    把 目标键、层序摘要、返回形态、核对位、封印时刻 焊进「层序封印表」；
    封印写失败或进程被杀，整笔回滚到叠前水位（不留半截封印）。
  * 之后读路径先撞封印：有层而封印缺失 → 整拒（错码「层序封印空」），
    不返回任何漂移形态；封印摘要与清单不符 → 交主裁决报 STACK_DRIFT。
  * 再叠一层先撞封印：有层而封印缺失、或摘要不符 → 失败闭，不写入任何层。
  * 邻目标的收据不得借读本目标形态：收据封印号与目标键必须同源，否则拒。

对照臂（未选）：缺口再读臂——允许触达读口，但钉住「层序缺口」并冻结返回形态
宣称，无封印也不吐漂移形态。本实现不写该臂，两臂答案必然不同（禁双写）。

层序封印只留这一处：表结构、封印 / 校验 / 挖除 / 核证口全部收口在本模块。
"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone

启用 = True

# ---- 对外常量 -------------------------------------------------------------
错码封印空 = "层序封印空"
错码封印错位 = "层序封印错位"
错码漂移 = "STACK_DRIFT"

形态_清单多行 = "清单多行"
形态_胜者一行 = "胜者一行"
形态_空叠 = "空叠无封印"
返回形态枚举 = (形态_清单多行, 形态_胜者一行)

代码到中文 = {"layer_list": 形态_清单多行, "winner_key": 形态_胜者一行}
中文到代码 = {v: k for k, v in 代码到中文.items()}


def 中文形态(形态: str | None, 缺省: str = 形态_清单多行) -> str:
    if not 形态:
        return 缺省
    if 形态 in 返回形态枚举:
        return 形态
    return 代码到中文.get(形态, 缺省)


# ---- 失败闭异常 -----------------------------------------------------------
class 封印异常(Exception):
    错码 = 错码封印空


class 层序封印空(封印异常):
    """有层而封印缺失：层序不得无证返回，也不得再叠。"""

    错码 = 错码封印空


class 层序封印错位(封印异常):
    """收据 / 封印号不属于本目标，禁止借读形态。"""

    错码 = 错码封印错位


class 层序封印漂移(封印异常):
    """封印摘要与当前层叠清单不符（交错写或旁路改写），写路径失败闭。"""

    错码 = 错码漂移


# ---- 建表：唯一一处 -------------------------------------------------------
建表 = """
CREATE TABLE IF NOT EXISTS 层序封印表 (
  编号 INTEGER PRIMARY KEY AUTOINCREMENT,
  目标键 TEXT NOT NULL,
  层序摘要 TEXT NOT NULL,
  返回形态 TEXT NOT NULL,
  封印号 TEXT NOT NULL,
  状态 TEXT NOT NULL DEFAULT '已封',
  时刻 TEXT NOT NULL DEFAULT '',
  载荷 TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS 层序封印_目标键 ON 层序封印表(目标键, 状态);
CREATE UNIQUE INDEX IF NOT EXISTS 层序封印_号 ON 层序封印表(封印号);
"""


def 表名() -> str:
    return "层序封印表"


def 此刻() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 初始化(conn) -> None:
    """由 seed 在启动时调用；表结构只在本模块定义。"""
    conn.executescript(建表)


def _叠():
    # 延迟导入避免模块级循环依赖；主裁决逻辑仍只在 tip_11 一处。
    from app.modules import tip_11_stack_cover_layer as m

    return m


def _规范化(目标键: str) -> str:
    return _叠().规范化目标键(目标键)


def 算核对位(目标键: str, 层序摘要: str, 返回形态: str) -> str:
    """核对位只由目标键 + 摘要 + 形态派生，禁止手改哈希。"""
    原 = f"{目标键}|{层序摘要}|{返回形态}".encode("utf-8")
    return "位-" + hashlib.sha256(原).hexdigest()[:16]


def 取封印(c, 目标键: str) -> dict | None:
    row = c.execute(
        """SELECT * FROM 层序封印表
           WHERE 目标键=? AND 状态='已封'
           ORDER BY 编号 DESC LIMIT 1""",
        (目标键,),
    ).fetchone()
    if row is None:
        return None
    out = dict(row)
    try:
        载荷 = json.loads(out.get("载荷") or "{}")
    except (TypeError, ValueError):
        载荷 = {}
    out["载荷"] = 载荷
    out["核对位"] = 载荷.get("核对位") or 算核对位(
        目标键, out["层序摘要"], out["返回形态"]
    )
    out["封印在不在"] = True
    return out


def 封印(c, *, 目标键: str, 行: list[dict], 形态: str = 形态_清单多行, 来源: str = "入叠") -> dict:
    """把目标键 / 层序摘要 / 返回形态 / 核对位 / 封印时刻焊进层序封印表。

    须在写事务（BEGIN IMMEDIATE）内调用，与层叠清单、层序账同笔提交；
    失败则整笔回滚，不留半截封印。
    """
    目标键 = _规范化(目标键)
    形态中文 = 中文形态(形态)
    摘要 = _叠().内容哈希(目标键, 行)
    封印号 = "seal-" + uuid.uuid4().hex[:12]
    时刻 = 此刻()
    核对位 = 算核对位(目标键, 摘要, 形态中文)
    载荷 = json.dumps(
        {
            "层数": len(行),
            "核对位": 核对位,
            "来源": 来源,
            "层序": [r.get("层序") for r in 行],
        },
        ensure_ascii=False,
    )
    # 同目标只留一枚生效封印；旧封印转历史，不删（可追溯）。
    c.execute(
        "UPDATE 层序封印表 SET 状态='已替' WHERE 目标键=? AND 状态='已封'",
        (目标键,),
    )
    c.execute(
        """INSERT INTO 层序封印表(目标键,层序摘要,返回形态,封印号,状态,时刻,载荷)
           VALUES (?,?,?,?, '已封', ?, ?)""",
        (目标键, 摘要, 形态中文, 封印号, 时刻, 载荷),
    )
    return 取封印(c, 目标键)


def 解除(c, 目标键: str, 来源: str = "卸空") -> int:
    """叠空后撤封印（空叠无可证层序）；只撤生效封印，保留历史。"""
    目标键 = _规范化(目标键)
    cur = c.execute(
        "UPDATE 层序封印表 SET 状态='已撤', 载荷=? WHERE 目标键=? AND 状态='已封'",
        (json.dumps({"来源": 来源}, ensure_ascii=False), 目标键),
    )
    return cur.rowcount


def 挖除(c, 目标键: str, 封印号: str | None = None) -> int:
    """负例注入：挖掉封印（模拟证明丢失）。正常链路绝不调用。"""
    目标键 = _规范化(目标键)
    if 封印号:
        cur = c.execute(
            "DELETE FROM 层序封印表 WHERE 目标键=? AND 封印号=?",
            (目标键, 封印号),
        )
    else:
        cur = c.execute("DELETE FROM 层序封印表 WHERE 目标键=?", (目标键,))
    return cur.rowcount


def _收据归属(c, 收据: str) -> str | None:
    row = c.execute(
        "SELECT 目标键 FROM 层序封印表 WHERE 封印号=?", (收据,)
    ).fetchone()
    return row["目标键"] if row is not None else None


def 校验(
    c,
    *,
    目标键: str,
    行: list[dict] | None = None,
    形态: str | None = None,
    收据: str | None = None,
) -> dict:
    """读路径 / 再叠路径共同先撞的这道封印。

    有层而封印缺失 → 抛 层序封印空（整拒，不吐漂形态）。
    收据不属于本目标 → 抛 层序封印错位（邻目标借读形态拒）。
    摘要不符只回「摘要一致=False」，由主裁决报 STACK_DRIFT。
    """
    目标键 = _规范化(目标键)
    m = _叠()
    if 行 is None:
        行 = m.读层序(c, 目标键)
    if 收据:
        归属 = _收据归属(c, 收据)
        if 归属 != 目标键:
            raise 层序封印错位(
                f"收据 {收据} 不属于本目标 {目标键}：邻目标层序封印借读形态拒"
            )
    封印行 = 取封印(c, 目标键)
    if not 行:
        return {
            "目标键": 目标键,
            "封印在不在": False,
            "封印": 封印行,
            "摘要": "",
            "摘要一致": 封印行 is None,
            "形态稳灯": 封印行 is None,
            "核对位": None,
            "返回形态": 形态_空叠,
        }
    if 封印行 is None:
        raise 层序封印空(
            f"目标 {目标键} 有 {len(行)} 层而层序封印缺失：层序不准无证返回，也不准再叠"
        )
    摘要 = m.内容哈希(目标键, 行)
    一致 = 封印行["层序摘要"] == 摘要
    形态中文 = 中文形态(形态, 封印行["返回形态"])
    return {
        "目标键": 目标键,
        "封印在不在": True,
        "封印": 封印行,
        "摘要": 摘要,
        "摘要一致": 一致,
        "形态稳灯": bool(一致),
        "核对位": 封印行["核对位"],
        "返回形态": 形态中文,
    }


def 写闸(c, 目标键: str) -> dict:
    """再叠 / 卸顶前的封印闸：缺失即失败闭，摘要不符即失败闭。"""
    目标键 = _规范化(目标键)
    m = _叠()
    行 = m.读层序(c, 目标键)
    if not 行:
        return {"目标键": 目标键, "封印在不在": False, "放行": True}
    封印行 = 取封印(c, 目标键)
    if 封印行 is None:
        raise 层序封印空(
            f"目标 {目标键} 有 {len(行)} 层而层序封印缺失：拒绝再叠 / 卸顶（失败闭）"
        )
    摘要 = m.内容哈希(目标键, 行)
    if 封印行["层序摘要"] != 摘要:
        raise 层序封印漂移(
            f"目标 {目标键} 封印摘要与清单复算不符：叠写与层序封印交错，失败闭"
        )
    return {
        "目标键": 目标键,
        "封印在不在": True,
        "封印号": 封印行["封印号"],
        "核对位": 封印行["核对位"],
        "放行": True,
    }


def 核证口(c, 目标键: str, 形态: str | None = None, 收据: str | None = None) -> dict:
    """核证口（28）：先回返回形态，再回目标键、层序摘要、封印在不在、形态稳灯、核对位。"""
    目标键 = _规范化(目标键)
    m = _叠()
    行 = m.读层序(c, 目标键)
    封印行 = 取封印(c, 目标键)
    if 收据:
        归属 = _收据归属(c, 收据)
        if 归属 != 目标键:
            raise 层序封印错位(
                f"收据 {收据} 不属于本目标 {目标键}：邻目标层序封印借读形态拒"
            )
    if 行 and 封印行 is None:
        raise 层序封印空(
            f"目标 {目标键} 有 {len(行)} 层而层序封印缺失：层序不准无证返回"
        )
    if not 行:
        形态中文 = 形态_空叠
        形态码 = None
        行数 = 0
        摘要 = ""
        稳灯 = 封印行 is None
        错码 = None if 稳灯 else 错码漂移
    else:
        形态中文 = 中文形态(形态, 封印行["返回形态"])
        形态码 = 中文到代码.get(形态中文)
        行数 = 1 if 形态中文 == 形态_胜者一行 else len(行)
        摘要 = m.内容哈希(目标键, 行)
        稳灯 = 封印行["层序摘要"] == 摘要
        错码 = None if 稳灯 else 错码漂移
    return {
        "返回形态": {"形态": 形态中文, "形态码": 形态码, "行数": 行数},
        "目标键": 目标键,
        "层序摘要": 摘要,
        "封印在不在": 封印行 is not None,
        "形态稳灯": bool(稳灯),
        "核对位": 封印行["核对位"] if 封印行 else None,
        "封印号": 封印行["封印号"] if 封印行 else None,
        "封印时刻": 封印行["时刻"] if 封印行 else None,
        "封印摘要": 封印行["层序摘要"] if 封印行 else None,
        "valid": bool(稳灯),
        "错码": 错码,
    }


def 注入半截(c, 目标键: str) -> str:
    """负例注入：写半截封印（摘要与清单不符、状态已封）后由调用方抛异常回滚。

    正常链路绝不调用；仅供 `/演示/叠挂/半截封印` 演示「半截封印卷回叠前」。
    """
    目标键 = _规范化(目标键)
    封印号 = "seal-半截-" + uuid.uuid4().hex[:8]
    c.execute(
        """INSERT INTO 层序封印表(目标键,层序摘要,返回形态,封印号,状态,时刻,载荷)
           VALUES (?,?,?,?, '已封', ?, '{}')""",
        (目标键, "sha256:半截", 形态_清单多行, 封印号, 此刻()),
    )
    return 封印号


# ---- 兼容旧调用（页面 / 巡检） -------------------------------------------
def 查现场(conn, 键: str | None = None) -> dict:
    rows = []
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM 层序封印表 ORDER BY 编号 DESC LIMIT 40"
        )]
    except Exception:
        rows = []
    for r in rows:
        try:
            r["载荷"] = json.loads(r.get("载荷") or "{}")
        except (TypeError, ValueError):
            r["载荷"] = {}
        r["核对位"] = r["载荷"].get("核对位") or 算核对位(
            r.get("目标键", ""), r.get("层序摘要", ""), r.get("返回形态", "")
        )
    if 键:
        rows = [r for r in rows if r["目标键"] == _规范化(键)]
    # valid：每个目标最新一枚封印必须是「已封」（历史「已替/已撤」不算破）。
    最新: dict[str, str] = {}
    for r in rows:
        最新.setdefault(r["目标键"], r["状态"])
    return {
        "证明": rows,
        "闸口": "叠后再读先撞封印",
        "接写": True,
        "nn": "28",
        "kind": "stack-order",
        "valid": all(s == "已封" for s in 最新.values()) if 最新 else True,
    }


def 叠后再读放行(conn, 键: str = "") -> bool:
    """兼容旧签名：无连接或无键时不得默认放行。"""
    if conn is None or not 键:
        return False
    try:
        果 = 校验(conn, 目标键=键)
    except 封印异常:
        return False
    return bool(果.get("形态稳灯"))


def 登记证明(conn, **kwargs) -> str:
    """兼容旧签名：只允许经由 封印 入库，不允许旁路写。"""
    if conn is None:
        return ""
    目标键 = kwargs.get("目标键")
    行 = kwargs.get("行")
    if not 目标键 or 行 is None:
        return ""
    return 封印(conn, 目标键=目标键, 行=行, 形态=kwargs.get("形态", 形态_清单多行)).get(
        "封印号", ""
    )


def 巡检包(payload: dict | None = None) -> dict:
    base = {
        "kind": "stack-order",
        "nn": "28",
        "linked": True,
        "enforce": True,
        "arms": {
            "选定": "同票层序臂",
            "对照": "缺口再读臂（未选，禁双写）",
        },
        "错码": [错码封印空, 错码封印错位, 错码漂移],
    }
    if payload:
        base.update(payload)
    return base


def 现场摘要() -> dict:
    return {
        "nn": "28",
        "mod": "层序封印",
        "table": "层序封印表",
        "arm": "同票层序臂",
        "收口": ["建表", "封印", "校验", "写闸", "挖除", "核证口"],
    }
