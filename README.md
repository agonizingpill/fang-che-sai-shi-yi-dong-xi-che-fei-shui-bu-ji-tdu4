# 房车赛事移动洗车废水捕集

岚沟房车赛后勤组给移动洗车点留存桶样和接液情况，溢漏复查后以满桶、接班空桶双号办理移交。

## 现场工作与联系人

模拟客户为岚沟房车赛后勤组。洗车工位、捕集桶对照样、稳健距离溢漏提示、废液桶移交；空桶确认码缺失无法核销　。

- 洗车工位集水登记 `wash_bays`，字段为 `tarp`（收集膜编号）、`rated_l`（接液额度 L）、`rubber_intact`（膜边复查完好）。模型约束位于 `backend/domain/wash_bays_model.py`，规则位于 `wash_bays_service.py`。
- 桶样与捕集读数 `water_checks`，字段为 `bay`（工位）、`expected_l`（水表出水 L）、`actual_l`（桶中回收 L）、`cloud_ntu`（浊度 NTU）、`baseline`（已签基线）。模型约束位于 `backend/domain/water_checks_model.py`，规则位于 `water_checks_service.py`。
- 溢漏异常与人工处置 `overflow_cards`，字段为 `reading`（桶样）、`distance`（平方稳健距离）、`cutoff`（留出阈值）、`state`（处置状态）、`token`（计算凭据）。模型约束位于 `backend/domain/overflow_cards_model.py`，规则位于 `overflow_cards_service.py`。
- 废液桶移交回执 `water_handoffs`，字段为 `ticket`（处置单）、`full_bucket`（满桶编号）、`empty_code`（对侧空桶确认码）、`receiver`（转运核对员）。模型约束位于 `backend/domain/water_handoffs_model.py`，规则位于 `water_handoffs_service.py`。
- 共享废水箱 `waste_tanks`，字段为 `capacity_l`（箱容 L），几处洗车工位共用一只。模型约束位于 `backend/domain/waste_tanks_model.py`。
- 废水箱预留单 `tank_reservations`，字段为 `tank`（共用废水箱）、`bay`（工位）、`planned_l`（计划用水 L）、`reserved_l`（按上界预留 L）、`actual_l`（称重实收 L）、`state`（已预留/已开洗/已称重）、`forecast`（拟合与上界凭据）。规则位于 `backend/domain/waste_tanks_service.py`。接单时用同工位已签桶样（`baseline`）做一元线性回归，按单侧 95% 预测区间上界预留箱容（实现见 `domain/tank_forecast.py`，t 分位数与回归均无第三方统计依赖）；样本不足或用水量无变差则暂缓开洗。废水箱行以 `SELECT ... FOR UPDATE` 加锁，两单并发也不超占；称重后以实收替掉预留，开洗与称重断线重试均幂等、不重复扣减。

团队为模拟的8 人赛事后勤班，负责流动洗车区的捕集桶。

工位薄膜记录、装卸读数、空桶编码以纸本交接。溢漏和随机波动难区分，补膜状态易跟错工位，满桶交走后空桶回执易失。

现场薄膜检查和签认读数组提交异常复查，下游收运人按满桶与空桶编码完成交换。

### 一天的业务操作

1. 08:15 核对 BAY-R 的膜边凭记 LINER-12。
2. 09:10 在 BAY-P 登记供水 46 L、捕集 14 L。
3. 10:20 用 27 条基线拟合，另外九条定阈。
4. 11:15 创建 LEAK-24 异常卡。
5. 13:00 确认 PATCH-17 补膜复查。
6. 14:45 对侧登记 EMP-21，完整核销 DR-17 及异常卡。

## 启动

```sh
cp .env.example .env
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

打开 `http://127.0.0.1:18327`。FastAPI OpenAPI 在 `http://127.0.0.1:19327/docs`。
Compose 运行 Nginx、Python FastAPI、独立 Redis 消费进程、SQL 数据库和 Redis，SQL 与 Redis 使用命名卷。
本机开发时，在 Python 3.11 环境安装 `backend/requirements.txt` 后从 backend 目录运行 `uvicorn core.app:app`。须提供 `DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`，`SEED_DEMO` 控制演示初始化。

| 演示账号 | 权限 |
|---|---|
| operator@demo.test | 提交领域记录和计算请求 |
| reviewer@demo.test | 提交记录并执行有业务约束的复核操作 |
| viewer@demo.test | 浏览业务台账 |

三个本地演示账号均使用 `DemoC0de!2026`。角色在 `backend/core/roles.py` 和 `frontend/src/store.js` 中声明。计算状态在 worker、queueing、API 和同一前端 store 中使用。

## 页面与接口

| 业务任务 | FastAPI 路由 | 页面 |
|---|---|---|
| 洗车工位集水登记 | `/wash_bays` /wash_bays/inspect-liner | `frontend/src/pages/wash_bays.js` |
| 桶样与捕集读数 | `/water_checks` /water_checks/weigh-bucket | `frontend/src/pages/water_checks.js` |
| 溢漏异常与人工处置 | `/overflow_cards` /overflow_cards/score-leak，/overflow_cards/open-overflow，/overflow_cards/confirm-patch | `frontend/src/pages/overflow_cards.js` |
| 废液桶移交回执 | `/water_handoffs` /water_handoffs/handoff-water | `frontend/src/pages/water_handoffs.js` |
| 共享废水箱容量调度 | `/waste_tanks` /waste_tanks/register，`/tank_reservations` /tank_reservations/open，/tank_reservations/accept-order，/tank_reservations/start-wash，/tank_reservations/weigh | `frontend/src/pages/waste_tanks.js` |

SQL 实体与约束在 `backend/domain` 下维护。前端使用原生 ES modules。核心算子为 稳健协方差 MCD。用稳健协方差估计捕集差与浊度的中心与分散，留出九条 0.95 分位与测试点平方 Mahalanobis 距离比较。共享废水箱预留则用同工位已签桶样对 (计划用水, 回收) 做最小二乘一元线性回归，以学生 t 单侧 95% 预测区间上界作为预留量，规则与无第三方依赖的分位数实现见 `backend/domain/tank_forecast.py`。服务层测试在 `backend/tests`（SQLite 临时库），用 `pytest` 运行。

记录仅含演示桶样，不用于任何真实环保判定。

[MIT](LICENSE)
