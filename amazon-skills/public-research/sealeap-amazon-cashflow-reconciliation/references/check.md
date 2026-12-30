# 亚马逊利润、库存、应收与银行回款勾稽 · 离线核验

在当前 Skill 目录用 Python 3.10 或更高版本运行示例。工具仅从本地读取，不接入外部系统。

```sh
python3 scripts/check.py references/check.example.json
```

每份 JSON 只含一个主体、店铺、期间及币种。scope 是这些维度的固定代号。balances 列四本账的期初 start 和期末 end，receivable 包含适用保留及在途款，inventory 用成本，payable 为应付，bank 为银行。events 逐行列同范围有符号变动 delta，event 在每本账内唯一，分拆需要独立行号。确实无流水要在对应余额明确 confirmed_no_activity 为 true。profit 为同期间利润，non_cash 为未在余额变化中处理的非现金加回，other_operating 和 other_cash 分别是有凭证的其他经营及非经营、汇兑调整。所有金额使用同一精度，未知勿填零。

## 合成案例预期

四账流水自身能对平，但预计 −7、银行实变 −9，unexplained 为 −2，结果 HOLD。ledger_gaps 与利润桥差额独立检查。

用自己的脱敏副本核查时保留字段类型和单位。未知金额不能填零。HOLD 表示待补资料或需复核，其他状态也不代替外部操作审批。
