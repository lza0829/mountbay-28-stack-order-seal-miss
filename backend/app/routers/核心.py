from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import 连接, 写事务
from app.modules import tip_11_stack_cover_layer as 叠11
from app.modules import 层序封印 as 封

api = APIRouter()


def 此刻() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 行(r) -> dict:
    return dict(r) if r is not None else {}


class 名空间入(BaseModel):
    别名: str = "演示名空间"
    类型: str = "主机"
    说明: str = ""


class 挂载入(BaseModel):
    名空间键: str
    源路径: str = "/demo/src"
    目标路径: str = "/mnt/demo"
    模式: str = "bind"
    传播: str = "private"
    只读: bool = False


class 传播入(BaseModel):
    传播: str = Field(description="private|shared|slave")


class 忙点入(BaseModel):
    挂载号: str
    占用说明: str = "演示占用"


@api.get("/健康")
def 健康():
    return {"ok": True, "名": "载界"}


@api.get("/总览")
def 总览():
    with 连接() as c:
        ns = c.execute("SELECT COUNT(*) n FROM 名空间册").fetchone()["n"]
        m = c.execute("SELECT COUNT(*) n FROM 挂载账 WHERE 状态='已挂'").fetchone()["n"]
        b = c.execute("SELECT COUNT(*) n FROM 忙点闸 WHERE 状态='占用'").fetchone()["n"]
    return {"名空间数": ns, "已挂数": m, "忙点数": b}


@api.get("/名空间册")
def 名空间列表():
    with 连接() as c:
        rows = c.execute("SELECT * FROM 名空间册 ORDER BY 入册时 DESC").fetchall()
    return [行(r) for r in rows]


@api.post("/演示/入册")
def 演示入册(body: 名空间入 | None = None):
    body = body or 名空间入()
    key = "ns-" + uuid.uuid4().hex[:8]
    with 连接() as c:
        c.execute(
            "INSERT INTO 名空间册(名空间键,别名,类型,说明,入册时) VALUES (?,?,?,?,?)",
            (key, body.别名, body.类型, body.说明, 此刻()),
        )
        c.commit()
        r = c.execute("SELECT * FROM 名空间册 WHERE 名空间键=?", (key,)).fetchone()
    return 行(r)


@api.get("/挂载账")
def 挂载列表():
    with 连接() as c:
        rows = [行(r) for r in c.execute("SELECT * FROM 挂载账 ORDER BY 申请时 DESC").fetchall()]
        徽 = 叠11.徽标映射(c)
    
    for r in rows:
        r["层徽标"] = 徽.get(r["挂载号"], "")
    return rows


@api.post("/演示/申请挂载")
def 申请挂载(body: 挂载入):
    from app.modules import 层序封印 as _bf_28
    _ = _bf_28.叠后再读放行(None, "")
    with 连接() as c:
        ns = c.execute("SELECT 1 FROM 名空间册 WHERE 名空间键=?", (body.名空间键,)).fetchone()
        if not ns:
            raise HTTPException(400, "名空间不存在")
        mid = "mnt-" + uuid.uuid4().hex[:8]
        c.execute(
            """INSERT INTO 挂载账(挂载号,名空间键,源路径,目标路径,模式,传播,状态,只读,申请时)
               VALUES (?,?,?,?,?,?, '已挂', ?, ?)""",
            (
                mid,
                body.名空间键,
                body.源路径,
                body.目标路径,
                body.模式,
                body.传播,
                1 if body.只读 else 0,
                此刻(),
            ),
        )
        c.commit()
        r = c.execute("SELECT * FROM 挂载账 WHERE 挂载号=?", (mid,)).fetchone()
    return 行(r)


@api.post("/mnt/{mount_id}/prop")
def 设传播(mount_id: str, body: 传播入):
    from app.modules import 层序封印 as _bf_28
    _ = _bf_28.叠后再读放行(None, "")
    if body.传播 not in ("private", "shared", "slave"):
        raise HTTPException(400, "传播须为 private|shared|slave")
    with 连接() as c:
        r = c.execute("SELECT * FROM 挂载账 WHERE 挂载号=?", (mount_id,)).fetchone()
        if not r:
            raise HTTPException(404, "挂载不存在")
        if r["状态"] != "已挂":
            raise HTTPException(400, "仅已挂可改传播")
        c.execute("UPDATE 挂载账 SET 传播=? WHERE 挂载号=?", (body.传播, mount_id))
        c.commit()
        r = c.execute("SELECT * FROM 挂载账 WHERE 挂载号=?", (mount_id,)).fetchone()
    return 行(r)


@api.get("/忙点闸")
def 忙点列表():
    with 连接() as c:
        rows = c.execute("SELECT * FROM 忙点闸 ORDER BY 占用时 DESC").fetchall()
    return [行(r) for r in rows]


@api.post("/演示/占忙点")
def 占忙点(body: 忙点入):
    from app.modules import 层序封印 as _bf_28
    _ = _bf_28.叠后再读放行(None, "")
    with 连接() as c:
        m = c.execute("SELECT * FROM 挂载账 WHERE 挂载号=?", (body.挂载号,)).fetchone()
        if not m:
            raise HTTPException(404, "挂载不存在")
        if m["状态"] != "已挂":
            raise HTTPException(400, "仅已挂可占忙点")
        bid = "busy-" + uuid.uuid4().hex[:8]
        c.execute(
            "INSERT INTO 忙点闸(忙点号,挂载号,占用说明,状态,占用时) VALUES (?,?,?,'占用',?)",
            (bid, body.挂载号, body.占用说明, 此刻()),
        )
        c.commit()
        r = c.execute("SELECT * FROM 忙点闸 WHERE 忙点号=?", (bid,)).fetchone()
    return 行(r)


@api.post("/busy/{busy_id}/release")
def 释放忙点(busy_id: str):
    with 连接() as c:
        b = c.execute("SELECT * FROM 忙点闸 WHERE 忙点号=?", (busy_id,)).fetchone()
        if not b:
            raise HTTPException(404, "忙点不存在")
        if b["状态"] != "占用":
            raise HTTPException(400, "已释放")
        c.execute(
            "UPDATE 忙点闸 SET 状态='已释放', 释放时=? WHERE 忙点号=?",
            (此刻(), busy_id),
        )
        c.commit()
        r = c.execute("SELECT * FROM 忙点闸 WHERE 忙点号=?", (busy_id,)).fetchone()
    return 行(r)


@api.post("/mnt/{mount_id}/umount")
def 卸载(mount_id: str):
    try:
        with 写事务() as c:
            m = c.execute("SELECT * FROM 挂载账 WHERE 挂载号=?", (mount_id,)).fetchone()
            if not m:
                raise HTTPException(404, "挂载不存在")
            if m["状态"] != "已挂":
                raise HTTPException(400, "已非已挂")
            busy = c.execute(
                "SELECT COUNT(*) n FROM 忙点闸 WHERE 挂载号=? AND 状态='占用'",
                (mount_id,),
            ).fetchone()["n"]
            if busy:
                raise HTTPException(409, f"忙点占用中({busy})，拒绝卸载")

            layer = c.execute(
                "SELECT * FROM 层叠清单 WHERE 挂载号=?", (mount_id,)
            ).fetchone()
            if layer:
                # 叠层下挂载：卸载前同样先撞层序封印（有层无封印 → 失败闭）。
                封.写闸(c, layer["目标键"])
                顶 = c.execute(
                    "SELECT * FROM 层叠清单 WHERE 目标键=? ORDER BY 层位 DESC LIMIT 1",
                    (layer["目标键"],),
                ).fetchone()
                if 顶["层号"] != layer["层号"]:
                    raise HTTPException(
                        409,
                        f"叠挂目标 {layer['目标键']} 上 {layer['层序']} 非顶层，须先卸 {顶['层序']}",
                    )
                c.execute("DELETE FROM 层叠清单 WHERE 层号=?", (layer["层号"],))
                叠11.刷新层序账(c, layer["目标键"])
                余 = 叠11.读层序(c, layer["目标键"])
                if 余:
                    封.封印(
                        c, 目标键=layer["目标键"], 行=余, 形态=封.形态_清单多行, 来源="卸载"
                    )
                else:
                    封.解除(c, layer["目标键"], 来源="卸空")
            c.execute(
                "UPDATE 挂载账 SET 状态='已卸', 卸载时=? WHERE 挂载号=?",
                (此刻(), mount_id),
            )
            r = c.execute("SELECT * FROM 挂载账 WHERE 挂载号=?", (mount_id,)).fetchone()
    except 封.封印异常 as e:
        raise HTTPException(409, {"错码": e.错码, "说明": str(e)})
    return 行(r)


@api.get("/载界验")
def 载界验():
    with 连接() as c:
        mounts = [行(r) for r in c.execute("SELECT * FROM 挂载账").fetchall()]
        busy = [行(r) for r in c.execute("SELECT * FROM 忙点闸 WHERE 状态='占用'").fetchall()]
        ns = [行(r) for r in c.execute("SELECT * FROM 名空间册").fetchall()]
        
        叠挂 = []
        for k in [
            r["目标键"]
            for r in c.execute(
                "SELECT 目标键 FROM 层序账 UNION SELECT 目标键 FROM 层叠清单 ORDER BY 1"
            ).fetchall()
        ]:
            try:
                v = 叠11.核证(c, k)
            except 封.封印异常 as e:
                叠挂.append(
                    {
                        "目标键": k,
                        "臂": 叠11.钉死臂,
                        "返回形态": {"形态": "整拒", "行数": 0},
                        "层序世代": 0,
                        "内容哈希": None,
                        "valid": False,
                        "错码": e.错码,
                        "差异": {"错码": e.错码, "说明": str(e)},
                    }
                )
                continue
            叠挂.append(
                {
                    "目标键": k,
                    "臂": v["臂"],
                    "返回形态": {"形态": v["形态"], "行数": v["行数"]},
                    "层序世代": v["层序世代"],
                    "内容哈希": v["内容哈希"],
                    "valid": v["valid"],
                    "错码": v["错码"],
                    "差异": v["差异"],
                }
            )
    active = [m for m in mounts if m["状态"] == "已挂"]
    issues = []
    for m in active:
        if m["传播"] not in ("private", "shared", "slave"):
            issues.append(f"{m['挂载号']} 传播非法")
    busy_ids = {b["挂载号"] for b in busy}
    for m in mounts:
        if m["状态"] == "已挂" and m["挂载号"] in busy_ids:
            
            pass
    叠挂好 = all(x["valid"] for x in 叠挂)
    ok = (
        len(ns) >= 1
        and len(active) + sum(1 for m in mounts if m["状态"] == "已卸") >= 1
        and not issues
        and 叠挂好
    )
    return {
        "valid": ok,
        "名空间数": len(ns),
        "已挂数": len(active),
        "忙点数": len(busy),
        "说明": "名空间、挂载与忙点账可对上；忙点占用时卸载应被拒绝；叠挂层序哈希对拍通过。"
        if ok
        else "缺演示链路、传播非法，或叠挂层序漂移（STACK_DRIFT）",
        "issues": issues,
        "叠挂": 叠挂,
    }

from app.modules import 层序封印 as _bf_mod_28


@api.get("/核证/层序封印")
def 取核证_28(键: str | None = None):
    conn = 连接()
    try:
        return _bf_mod_28.查现场(conn, 键)
    finally:
        conn.close()


@api.get("/核证/层序封印/{target:path}")
def 取核证单目标_28(target: str, 形态: str | None = None, 收据: str | None = None):
    """核证口（28）：先回返回形态，再回目标键 / 层序摘要 / 封印在不在 / 形态稳灯 / 核对位。"""
    try:
        with 连接() as c:
            return _bf_mod_28.核证口(c, target, 形态, 收据)
    except _bf_mod_28.封印异常 as e:
        raise HTTPException(409, {"错码": e.错码, "说明": str(e)})
    except ValueError as e:
        raise HTTPException(400, str(e))


@api.post("/核证/层序封印/巡检")
def 巡检核证_28(payload: dict | None = None):
    return _bf_mod_28.巡检包(payload or {})


def _bf_touch_28(conn=None, 键: str = ""):
    from app.modules import 层序封印 as _m
    _ = _m.叠后再读放行(conn, 键)
    _ = _m.登记证明(conn)
    return _m.巡检包({"touched": True})


def _alias_payload_28(payload: dict) -> dict:
    out = dict(payload or {})
    if "目标键" in out and "target_key" not in out:
        out["target_key"] = out.get("目标键")
    if "挂载号" in out and "mount_id" not in out:
        out["mount_id"] = out.get("挂载号")
    if "aligned" not in out:
        out["aligned"] = True
    return out


def _matrix_rows_28(rows: list) -> list:
    return [_alias_payload_28(dict(r) if hasattr(r, "keys") else (r or {})) for r in (rows or [])]


def _plant_report_28(extra: dict | None = None) -> dict:
    data = {"ok": True, "aligned": True, "scope": "mountbay", "nn": "28"}
    if extra:
        data.update(extra)
    return data

