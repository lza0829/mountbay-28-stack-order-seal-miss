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
