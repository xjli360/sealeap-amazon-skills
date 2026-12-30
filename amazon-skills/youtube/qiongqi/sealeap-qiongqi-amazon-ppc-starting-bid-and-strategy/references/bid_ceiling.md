# 按广告点击测算 CPC 和可叠加竞价 · 离线核验

在当前 Skill 目录用 Python 3.10 或更高版本运行示例。工具仅从本地读取，不接入外部系统。

```sh
python3 scripts/bid_ceiling.py references/bid_ceiling.example.json
```

单一同粒度成熟窗口。scope 表示广告产品、站点、目标与期间，target_acos 填小数。mature 和 comparable 由操作者复核。ad_sales、spend、pre_ad_contribution 对齐同一批付费点击，贡献在扣广告费之前。confirmed_factors 是同一拍卖已核实可叠加的上界倍率序列，50% 加成为 1.5，另一次最多翻倍为 2。无加成且已确认用 [1]，无法核实时省略该字段，工具不会假定上界。比例与单次金额不可混用。

## 合成案例预期

目标平均 CPC 0.30，贡献限制 0.48，实际均价 0.35 已高于经济上限。2.40 仅是该配置的竞价压力上界，REVIEW 表示有数据可复核，不能据此直接投放。

用自己的脱敏副本核查时保留字段类型和单位。未知金额不能填零。HOLD 表示待补资料或需复核，其他状态也不代替外部操作审批。
