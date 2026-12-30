# 美国买赠活动费与跨月扣账 · 离线核验

在当前 Skill 目录用 Python 3.10 或更高版本运行示例。工具仅从本地读取，不接入外部系统。

```sh
python3 scripts/promotion_fees.py references/promotion_fees.example.json
```

完整单活动台账，不能只传本月或只传有销量的日子。market/kind 支持美国 US/buy_get、印度 IN/deal、日本 JP/buy_get，各自只使用当地币和生效后日期。terms_confirmed 表示已核当期费表、例外及跨期首笔固定项。每个 line 唯一，day 为当地日期，ran 表示当天确实运行，eligible_sales 是折后可计费销售额。印度另填 parent，非变体使用独立 ASIN。同父同日先汇总，零销量运行日填 0，缺行不能推断未运行。活动 ID 用 promotion，每行与总表一致。退货、异议调整、税及其他并行活动费用不直接冲减本表。输出未按币种取整的估计，以实际结算复核。

## 合成案例预期

美国示例两期分别 1,205 和 800 美元，合计 2,005。印度用独立的父体日上限，日本用独立的活动上限。

用自己的脱敏副本核查时保留字段类型和单位。未知金额不能填零。HOLD 表示待补资料或需复核，其他状态也不代替外部操作审批。
