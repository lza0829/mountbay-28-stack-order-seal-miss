import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

const 夹具链 = [
  ["layer_list/正例_三层.json", "正例·三层（list 臂）"],
  ["layer_list/负例_抹胜者.json", "负例·抹胜者"],
  ["winner_key/形态对照.json", "对照·胜者形态（派生）"],
  ["winner_key/负例_双真相.json", "负例·双真相"],
  ["assert_stack_hash.py", "assert_stack_hash.py · 一键断言"],
  ["race_double_stack.py", "race_double_stack.py · 双线程抢锁"],
  ["README.md", "夹具 README"],
];

export default function 叠挂页() {
  const [目标键, set目标键] = useState("/stack/demo");
  const [形态, set形态] = useState("layer_list");
  const [cover, setCover] = useState(null);
  const [targets, setTargets] = useState([]);
  const [err, setErr] = useState("");

  const 规范键 = (t) => (t.startsWith("/") ? t : `/${t}`);
  const load = useCallback(
    async (t = 目标键, s = 形态) => {
      const [cv, ts] = await Promise.all([
        get(`/stack/cover${规范键(t)}?形态=${s}`),
        get("/stack/targets"),
      ]);
      setCover(cv);
      setTargets(ts);
    },
    [目标键, 形态]
  );
  useEffect(() => {
    load().catch((e) => setErr(String(e)));
  }, [形态]);

  async function 跑(fn) {
    setErr("");
    try {
      await fn();
      await load();
    } catch (e) {
      setErr(String(e));
    }
  }
  const 叠一层 = () =>
    跑(() =>
      post("/stack/push", {
        目标键,
        源路径: `/var/stack/层${String(Date.now()).slice(-4)}`,
      })
    );
  const 卸顶层 = () => 跑(() => post("/stack/pop", { 目标键 }));

  return (
    <div>
      <div className="牌">
        <h2>叠挂页 · 覆盖裁决</h2>
        <p>
          钉死臂：层叠清单表内容哈希臂（layer_list）——清单表为唯一真相源，读按中文层序字段稳定排序返回多行；
          胜者形态仅派生，不另写真相。
        </p>
        <div className="行">
          <input
            value={目标键}
            onChange={(e) => set目标键(e.target.value)}
            style={{ minWidth: "16rem" }}
          />
          <button className="主钮" onClick={叠一层}>叠一层</button>
          <button onClick={卸顶层}>卸顶层</button>
          <button onClick={() => load().catch((e) => setErr(String(e)))}>重新核证</button>
          {["layer_list", "winner_key"].map((s) => (
            <button
              key={s}
              className={形态 === s ? "主钮" : ""}
              onClick={() => set形态(s)}
            >
              {s === "layer_list" ? "清单形态" : "胜者形态（派生）"}
            </button>
          ))}
        </div>
        <p className="静">
          切换形态只改后端返回的展示形态，哈希始终来自清单真相同一份，前端不得手改；
          返回行由后端裁决返回，前端不过滤、不排序、不用 CSS 藏下层冒充裁决。
        </p>
        {err && <p className="bad">{err}</p>}
      </div>

      {cover && (
        <div className="牌">
          <h2>
            核证 · <span className="path">{cover.目标键}</span>{" "}
            <span className={cover.valid ? "ok" : "bad"}>
              {cover.valid ? "通过" : `漂移 ${cover.错码}`}
            </span>
          </h2>
          <div className="格网">
            <div className="格"><span className="静">真相源</span><b>{cover.真相源}</b></div>
            <div className="格"><span className="静">返回形态</span><b>{cover.形态}·{cover.行数}行</b></div>
            <div className="格"><span className="静">层序世代</span><b>{cover.层序世代}</b></div>
            <div className="格"><span className="静">对拍</span><b>{cover.内容哈希 === cover.账哈希 ? "相符" : "分叉"}</b></div>
          </div>
          <p className="静">内容哈希 <span className="path">{cover.内容哈希}</span></p>
          <p className="静">层序账哈希 <span className="path">{cover.账哈希 ?? "（无账）"}</span></p>
          {cover.差异 && (
            <p className="bad">
              {cover.差异.错码}：{cover.差异.说明}
            </p>
          )}
          <table className="表">
            <thead>
              <tr><th>层序</th><th>挂载号</th><th>源路径</th><th>名空间</th><th>入叠时</th></tr>
            </thead>
            <tbody>
              {cover.行.map((r) => (
                <tr key={r.层号}>
                  <td>{r.层序}</td>
                  <td className="path">{r.挂载号}</td>
                  <td className="path">{r.源路径}</td>
                  <td className="path">{r.名空间键}</td>
                  <td className="静">{r.入叠时}</td>
                </tr>
              ))}
              {cover.行.length === 0 && (
                <tr><td colSpan="5" className="静">空叠：该目标当前无层</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <div className="牌">
        <h2>层序真相表</h2>
        <table className="表">
          <thead>
            <tr>
              <th>目标键</th><th>真相源类型</th><th>返回形态</th><th>哈希</th><th>世代</th><th>校验</th>
            </tr>
          </thead>
          <tbody>
            {targets.map((t) => (
              <tr key={t.目标键}>
                <td className="path">{t.目标键}</td>
                <td>{t.真相源}（{t.臂}）</td>
                <td>{t.返回形态.形态}·{t.返回形态.行数}行</td>
                <td className="path">{t.内容哈希.slice(0, 27)}…</td>
                <td>{t.层序世代}</td>
                <td className={t.valid ? "ok" : "bad"}>{t.valid ? "通过" : t.错码}</td>
              </tr>
            ))}
            {targets.length === 0 && (
              <tr><td colSpan="6" className="静">暂无叠挂目标，先「叠一层」。</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="牌">
        <h2>夹具与自动化（fixtures/11-stack-cover-layer）</h2>
        <p>正负例一键跑断言：<code>python3 assert_stack_hash.py</code> ・ 双线程抢锁：<code>python3 race_double_stack.py</code></p>
        <div className="行">
          {夹具链.map(([p, l]) => (
            <a key={p} className="钮" href={`/api/预置/叠挂/${p}`} target="_blank" rel="noreferrer">
              {l}
            </a>
          ))}
        </div>
      </div>
    </div>
  );
}
