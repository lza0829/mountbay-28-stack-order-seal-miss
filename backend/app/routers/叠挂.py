
"""叠挂覆盖裁决路由：核证 GET /stack/cover/{目标键} 与叠/卸/故障注入链路。"""
from __future__ import annotations

import sqlite3
import time
import uuid

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.db import 写事务, 连接, 预置目录
from app.modules import tip_11_stack_cover_layer as 叠
from app.modules import 层序封印 as 封

api = APIRouter()


class 叠层入(BaseModel):
    目标键: str = Field(description="同目标连叠的目标路径，规范化后入清单")
    源路径: str = "/var/stack/层"
    名空间键: str = "ns-stack-demo"
    挂载号: str | None = Field(None, description="可指定（夹具定死用），缺省自动生成")
    只读: bool = False
    拥塞毫秒: int = Field(0, ge=0, le=5000, description="演示用：持锁模拟慢写")
    锁超时毫秒: int = Field(5000, ge=0, le=30000, description="抢叠锁等待上限，超时失败闭")


class 目标入(BaseModel):
    目标键: str


def _规范化或400(原始: str) -> str:
    try:
        return 叠.规范化目标键(原始)
    except ValueError as e:
        raise HTTPException(400, str(e))


def _锁失败闭(e: sqlite3.OperationalError):
    if "locked" in str(e).lower():
        raise HTTPException(
            409,
            {
                "错码": 叠.错码锁,
                "说明": "叠锁竞争超时，失败闭：未写入任何层，已提交层序不受影响",
            },
        )
    raise


def _封印失败闭(e: 封.封印异常):
    """层序封印闸失败闭：一律 409 + 中文错码，不写入、不吐形态。"""
    raise HTTPException(409, {"错码": e.错码, "说明": str(e)})


@api.post("/stack/push")
def 叠层(body: 叠层入):
    """同目标叠新层：挂载账+层叠清单+层序账同票提交；并发双叠失败闭。"""
    目标键 = _规范化或400(body.目标键)
    挂载号 = body.挂载号 or ("mnt-" + uuid.uuid4().hex[:8])
    if not 叠.挂载号正则.match(挂载号):
        raise HTTPException(400, "挂载号仅允许字母数字、-、_ 且不超过 64 字符")
    try:
        with 写事务(body.锁超时毫秒 / 1000) as c:
            c.execute(
                "INSERT OR IGNORE INTO 名空间册(名空间键,别名,类型,说明,入册时) VALUES (?,?,?,?,?)",
                (body.名空间键, "叠挂演示名空间", "主机", "叠挂链路自动入册", 叠.此刻()),
            )
            if body.拥塞毫秒:
                time.sleep(body.拥塞毫秒 / 1000)  
            果 = 叠.入叠(
                c,
                目标键=目标键,
                名空间键=body.名空间键,
                源路径=body.源路径,
                挂载号=挂载号,
                只读=1 if body.只读 else 0,
            )
    except sqlite3.OperationalError as e:
        _锁失败闭(e)
    except 封.封印异常 as e:
        _封印失败闭(e)
    except sqlite3.IntegrityError as e:
        raise HTTPException(409, f"叠层冲突，失败闭（未写入任何层）：{e}")
    return 果


@api.post("/stack/pop")
def 卸顶(body: 目标入):
    """卸上层：按钉死臂刷新层序账并重算哈希（同票）。"""
    目标键 = _规范化或400(body.目标键)
    try:
        with 写事务() as c:
            果 = 叠.卸顶(c, 目标键=目标键)
    except 叠.忙点占用 as e:
        raise HTTPException(409, str(e))
    except LookupError as e:
        raise HTTPException(404, str(e))
    except 封.封印异常 as e:
        _封印失败闭(e)
    except sqlite3.OperationalError as e:
        _锁失败闭(e)
    return 果


@api.get("/stack/cover/{target:path}")
def 核证(target: str, 形态: str | None = None, 收据: str | None = None):
    """读裁决核证：先撞层序封印；有层无封印整拒「层序封印空」，邻目标收据拒，漂移即 STACK_DRIFT。"""
    try:
        with 连接() as c:
            return 叠.核证(c, target, 形态, 收据)
    except 封.封印异常 as e:
        _封印失败闭(e)
    except ValueError as e:
        raise HTTPException(400, str(e))


@api.get("/stack/cover28/{target:path}")
def 核证口28(target: str, 形态: str | None = None, 收据: str | None = None):
    """核证口（28）：先回返回形态，再回目标键、层序摘要、封印在不在、形态稳灯、核对位。"""
    try:
        with 连接() as c:
            return 封.核证口(c, target, 形态, 收据)
    except 封.封印异常 as e:
        _封印失败闭(e)
    except ValueError as e:
        raise HTTPException(400, str(e))


@api.get("/stack/targets")
def 目标们():
    """全部叠挂目标：按目标键展示钉死臂返回形态（叠挂页三列表与载界验同源）。"""
    out = []
    with 连接() as c:
        keys = [
            r["目标键"]
            for r in c.execute(
                """SELECT 目标键 FROM 层序账
                   UNION SELECT 目标键 FROM 层叠清单 ORDER BY 1"""
            ).fetchall()
        ]
        for k in keys:
            try:
                v = 叠.核证(c, k)
            except 封.封印异常 as e:
                out.append(
                    {
                        "目标键": k,
                        "臂": 叠.钉死臂,
                        "真相源": 叠.真相源,
                        "层序世代": 0,
                        "层数": 0,
                        "返回形态": {"形态": "整拒", "行数": 0},
                        "内容哈希": None,
                        "valid": False,
                        "错码": e.错码,
                    }
                )
                continue
            out.append(
                {
                    "目标键": k,
                    "臂": v["臂"],
                    "真相源": v["真相源"],
                    "层序世代": v["层序世代"],
                    "层数": len(v["层序"]),
                    "返回形态": {"形态": v["形态"], "行数": v["行数"]},
                    "内容哈希": v["内容哈希"],
                    "valid": v["valid"],
                    "错码": v["错码"],
                }
            )
    return out





@api.post("/演示/叠挂/半截叠层")
def 半截叠层(body: 目标入):
    """模拟杀进程：事务内只写半截（层行而未刷账）即崩，整笔回滚到叠前水位。"""
    目标键 = _规范化或400(body.目标键)

    class 模拟被杀(Exception):
        pass

    try:
        with 写事务() as c:
            层位 = c.execute(
                "SELECT COALESCE(MAX(层位),0) m FROM 层叠清单 WHERE 目标键=?", (目标键,)
            ).fetchone()["m"] + 1
            c.execute(
                """INSERT INTO 层叠清单(层号,目标键,名空间键,挂载号,源路径,层序,层位,入叠时)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    "lay-" + uuid.uuid4().hex[:8],
                    目标键,
                    "ns-stack-demo",
                    "mnt-" + uuid.uuid4().hex[:8],
                    "/var/stack/半截",
                    叠.层序文(层位),
                    层位,
                    叠.此刻(),
                ),
            )
            raise 模拟被杀("模拟 kill -9：层序账尚未同票刷新")
    except 模拟被杀:
        pass  
    with 连接() as c:
        return {"已回滚": True, "说明": "半截叠层整笔回滚到叠前水位", "核证": 叠.核证(c, 目标键)}


@api.post("/演示/叠挂/注入双真相")
def 注入双真相(body: 目标入):
    """负例：胜者键影表与层叠清单并行写入 → 核证必须 STACK_DRIFT。"""
    目标键 = _规范化或400(body.目标键)
    with 写事务() as c:
        顶 = c.execute(
            "SELECT 挂载号 FROM 层叠清单 WHERE 目标键=? ORDER BY 层位 DESC LIMIT 1",
            (目标键,),
        ).fetchone()
        c.execute(
            "INSERT OR REPLACE INTO 胜者键影(目标键,胜者挂载号,写入时) VALUES (?,?,?)",
            (目标键, 顶["挂载号"] if 顶 else "mnt-幽灵", 叠.此刻()),
        )
    return {"已注入": True, "说明": "胜者键影表已并写 —— 双真相负例，核证应报 STACK_DRIFT"}


@api.post("/演示/叠挂/抹胜者")
def 抹胜者(body: 目标入):
    """负例：旁路抹掉顶层（胜者）行而不刷新层序账 → 再读不得静默绿。"""
    目标键 = _规范化或400(body.目标键)
    with 写事务() as c:
        cur = c.execute(
            """DELETE FROM 层叠清单
               WHERE 目标键=? AND 层位=(SELECT MAX(层位) FROM 层叠清单 WHERE 目标键=?)""",
            (目标键, 目标键),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "目标无层可抹")
    return {"已抹": True, "说明": "顶层（胜者）行被旁路抹除，层序账未刷新 —— 核证不得静默绿"}


@api.post("/演示/叠挂/挖封印")
def 挖封印(body: 目标入):
    """负例：挖掉本目标层序封印（模拟证明丢失）——再读须整拒「层序封印空」。

    选定臂：同票层序臂。封印挖除后，读与再叠一律失败闭，形态不漂、不吐。
    """
    目标键 = _规范化或400(body.目标键)
    with 写事务() as c:
        n = 封.挖除(c, 目标键)
    return {"已挖": n, "说明": "层序封印已挖除 —— 再读须整拒「层序封印空」，再叠须失败闭"}


@api.post("/演示/叠挂/半截封印")
def 半截封印(body: 目标入):
    """负例：事务内写入半截封印即崩，整笔回滚——封印仍停在上次成功水位（叠前）。"""
    目标键 = _规范化或400(body.目标键)

    class 模拟被杀(Exception):
        pass

    try:
        with 写事务() as c:
            封.注入半截(c, 目标键)
            raise 模拟被杀("模拟 kill -9：封印已写半截即崩")
    except 模拟被杀:
        pass
    with 连接() as c:
        return {
            "已回滚": True,
            "说明": "半截封印整笔回滚到叠前水位",
            "核证口": 封.核证口(c, 目标键),
        }


@api.post("/演示/叠挂/清场")
def 清场(body: 目标入):
    """测试复位：清空目标的层、账、影（夹具一键断言前置）。"""
    目标键 = _规范化或400(body.目标键)
    with 写事务() as c:
        ids = [
            r["挂载号"]
            for r in c.execute(
                """SELECT 挂载号 FROM 层叠清单 WHERE 目标键=?
                   UNION SELECT 挂载号 FROM 挂载账 WHERE 目标路径=? AND 挂载号 LIKE 'mnt-%'""",
                (目标键, 目标键),
            ).fetchall()
        ]
        n层 = c.execute("DELETE FROM 层叠清单 WHERE 目标键=?", (目标键,)).rowcount
        for mid in ids:
            c.execute("DELETE FROM 挂载账 WHERE 挂载号=?", (mid,))
        n账 = c.execute("DELETE FROM 层序账 WHERE 目标键=?", (目标键,)).rowcount
        n影 = c.execute("DELETE FROM 胜者键影 WHERE 目标键=?", (目标键,)).rowcount
        # 层序封印只经「层序封印」模块的收口接口清除。
        n封 = 封.挖除(c, 目标键)
    return {"已清": True, "清层": n层, "清账": n账, "清影": n影, "清封": n封, "挂载号": ids}


@api.get("/预置/叠挂/{p:path}")
def 取预置(p: str):
    """只读伺服 fixtures/11-stack-cover-layer 下的夹具与脚本（叠挂页同屏可点）。"""
    base = (预置目录 / "11-stack-cover-layer").resolve()
    f = (base / p).resolve()
    try:
        f.relative_to(base)
    except ValueError:
        raise HTTPException(404, "越界")
    if not f.is_file():
        raise HTTPException(404, "夹具不存在")
    return FileResponse(f)
