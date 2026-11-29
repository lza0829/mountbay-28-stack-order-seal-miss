import React, { useEffect, useState } from "react";
import { get } from "../api.js";

export default function 载界验() {
  const [v, setV] = useState(null);
  const [err, setErr] = useState("");
  const load = () => get("/载界验").then(setV).catch((e) => setErr(String(e)));
  useEffect(() => { load(); }, []);
  return (
    <div className="牌">
      <h2>载界验</h2>
      <p>核对名空间、挂载与忙点账是否自洽。</p>
      <div className="行"><button onClick={load}>重新核对</button></div>
      {err && <p className="bad">{err}</p>}
      {v && (
        <>
          <p className={v.valid ? "ok" : "bad"}>{v.valid ? "通过" : "未过"} · {v.说明}</p>
          <div className="格网">
            <div className="格"><span className="静">名空间</span><b>{v.名空间数}</b></div>
            <div className="格"><span className="静">已挂</span><b>{v.已挂数}</b></div>
            <div className="格"><span className="静">忙点</span><b>{v.忙点数}</b></div>
          </div>
          <h3>叠挂 · 按目标键展示钉死臂返回形态</h3>
          <table className="表">
            <thead>
              <tr><th>目标键</th><th>臂</th><th>返回形态</th><th>世代</th><th>内容哈希</th><th>校验</th></tr>
            </thead>
            <tbody>
              {(v.叠挂 || []).map((s) => (
                <tr key={s.目标键}>
                  <td className="path">{s.目标键}</td>
                  <td>{s.臂}</td>
                  <td>{s.返回形态.形态}·{s.返回形态.行数}行</td>
                  <td>{s.层序世代}</td>
                  <td className="path">{s.内容哈希.slice(0, 27)}…</td>
                  <td className={s.valid ? "ok" : "bad"}>
                    {s.valid ? "通过" : `${s.错码}：${s.差异 ? s.差异.说明 : ""}`}
                  </td>
                </tr>
              ))}
              {(!v.叠挂 || v.叠挂.length === 0) && (
                <tr><td colSpan="6" className="静">暂无叠挂目标。</td></tr>
              )}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}
