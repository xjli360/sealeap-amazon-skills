# 预算提前耗尽的增量贡献检验 · 离线核验

在当前 Skill 目录用 Python 3.10 或更高版本运行示例。工具仅从本地读取，不接入外部系统。

```sh
python3 scripts/budget_delta.py references/budget_delta.example.json
```

只用于同一市场同一单品、贡献稳定、可比且已成熟的加预算对照。base_spend 与 test_spend 是实际花费。extra_retained_orders 使用留存订单差，可为负。unit_pre_ad_contribution 为单个留存订单的广告前贡献。若商品组合不同，改用两组实际贡献总额之差。

## 合成案例预期

额外支出 30，需 3 个额外留存订单才覆盖。本例只多 2 单，净差 −6，结果 HOLD。未证明因果。

用自己的脱敏副本核查时保留字段类型和单位。未知金额不能填零。HOLD 表示待补资料或需复核，其他状态也不代替外部操作审批。
