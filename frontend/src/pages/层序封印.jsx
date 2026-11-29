import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

export default function 页层序封印() {
  const [target, setTarget] = useState("/stack/demo");
  const [现场, set现场] = useState(null);
  const [口, set口] = useState(null);
  const [err, setErr] = useState("");

  const 规范 = (t) => (t.startsWith("/") ? t : `/${t}`);
  const reload = useCallback(async () => {
    setErr("");
    try {
      const a = await get("/核证/层序封印");
      set现场(a);
      const b = await get(`/核证/层序封印${规范(target)}`).catch((e) => ({ 整拒: String(e.message || e) }));      set口(b);
    } catch (e) {
      setErr(String(e.message || e));
    }
  }, [target]);

  useEffect(() => { reload(); }, [reload]);

  const 挖 = async () => {
    setErr("");
    try {
      await post("/演示/叠挂/挖封印", { 目标键: target });
      await reload();
    } catch (e) {
      setErr(String(e.message || e));
    }
  };

  const 表 = 现场?.证明 || [];

  return (
    <div>
      <div className="牌">
        <h2>层序封印核证</h2>
        <p>
          同票层序臂：叠层成功时把目标键、层序摘要、返回形态、核对位、封印时刻同笔焊进层序封印表；
          之后读 / 再叠都先撞封印。有层而封印缺失 → 错码「层序封印空」，整拒不吐漂移形态。
        </p>
        <div className="行">
          <input value={target} onChange={(e) => setTarget(e.target.value)} style={{ minWidth: "16rem" }} />
          <button className="主钮" onClick={reload}>刷新核证</button>
          <button onClick={挖}>挖封印（负例）</button>
        </div>
        {err && <p className="bad">{err}</p>}
      </div>

      {口 && (
        <div className="牌">
          <h2>
            核证口〔28〕· <span className="path">{target}</span>{" "}
            {口.整拒
              ? <span className="bad">整拒 {口.整拒}</span>
              : <span className={口.形态稳灯 ? "ok" : "bad"}>{口.形态稳灯 ? "形态稳灯" : `漂 ${口.错码 || ""}`}</span>}
          </h2>
          {!口.整拒 && (
            <>
              <div className="格网">
                <div className="格"><span className="静">返回形态</span><b>{口.返回形态?.形态}·{口.返回形态?.行数}行</b></div>
                <div className="格"><span className="静">封印在不在</span><b>{口.封印在不在 ? "在" : "空"}</b></div>
                <div className="格"><span className="静">形态稳灯</span><b>{口.形态稳灯 ? "稳" : "漂"}</b></div>
                <div className="格"><span className="静">核对位</span><b>{口.核对位 ?? "—"}</b></div>
              </div>
              <p className="静">层序摘要 <span className="path">{口.层序摘要 || "（无）"}</span></p>
            </>
          )}
        </div>
      )}

      <div className="牌">
        <h2>层序封印表（最近 {表.length} 条 · 只许留这一处）</h2>
        <table className="表">
          <thead>
            <tr><th>编号</th><th>目标键</th><th>层序摘要</th><th>返回形态</th><th>核对位</th><th>封印号</th><th>状态</th><th>时刻</th></tr>
          </thead>
          <tbody>
            {表.map((r) => (
              <tr key={r.编号}>
                <td>{r.编号}</td>
                <td className="path">{r.目标键}</td>
                <td className="path">{(r.层序摘要 || "").slice(0, 20)}…</td>
                <td>{r.返回形态}</td>
                <td className="path">{r.核对位}</td>
                <td className="path">{r.封印号}</td>
                <td className={r.状态 === "已封" ? "ok" : "静"}>{r.状态}</td>
                <td className="静">{r.时刻}</td>
              </tr>
            ))}
            {表.length === 0 && <tr><td colSpan="8" className="静">暂无封印，先叠一层。</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
