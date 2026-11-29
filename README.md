# 载界（mountbay）

系统与底层 · 操作系统/内核 · 挂载子系统模拟  
前端 http://127.0.0.1:7200 · 接口 http://127.0.0.1:12200

```bash
docker compose up -d --build
```

## 叠挂覆盖裁决（tip_11）

同目标多层叠挂的读裁决：钉死「层叠清单表内容哈希臂」——清单表为唯一真相源，
读按中文层序字段稳定排序返回多行，核证对清单字节复算哈希与层序账对拍，
漂移即 `STACK_DRIFT`；胜者徽标/形态仅派生，禁止跨臂双写。

- 核证：`GET /stack/cover/{目标键}`（回目标、层序、返回形态、内容哈希、valid）
- 页面：`/叠挂页`（核证哈希、真相源类型/返回形态/哈希三列表、夹具同屏可点）
- 夹具与自动化：`fixtures/11-stack-cover-layer/`

```bash
python3 fixtures/11-stack-cover-layer/assert_stack_hash.py   # 正负例一键断言
python3 fixtures/11-stack-cover-layer/race_double_stack.py   # 双线程抢锁
```

## 层序封印（28 · 同票层序臂）

叠挂成功时把 **目标键 / 层序摘要 / 返回形态 / 核对位 / 封印时刻** 与清单、账同笔焊进
层序封印表；之后 **读路径和再叠一层都先撞这道封印**：

- 有层而封印缺失 → 读 / 再叠一律整拒，错码 `层序封印空`（不吐漂移形态，也不得再叠）；
- 封印摘要与清单复算不符 → 主裁决 `STACK_DRIFT`，再叠失败闭；
- 邻目标收据借读本目标形态 → 拒（`层序封印错位`）；半截封印整笔回滚到叠前。

选定臂：**同票层序臂**；对照臂「缺口再读臂」未选、不写（两臂对「挖封印后再读」答案必须不同）。
层序封印只收口在 `backend/app/modules/层序封印/`，表结构也只在那里定义一处。

- 核证口：`GET /stack/cover28/{目标键}`（先返回形态，再目标键 / 层序摘要 / 封印在不在 / 形态稳灯 / 核对位）
- 页面：`/层序封印`；叠挂页可「演示第三层叠挂」「挖封印」「半截封印」
- 夹具：`fixtures/11-stack-cover-layer/层序同票夹/` 与 `再读缺口夹/`

```bash
python3 fixtures/11-stack-cover-layer/assert_stack_order_seal.py
python3 fixtures/11-stack-cover-layer/race_seal_vs_read.py
```
