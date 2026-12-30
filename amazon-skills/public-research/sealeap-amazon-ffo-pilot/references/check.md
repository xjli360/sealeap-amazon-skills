# FFO 源仓试销与常规履约比较 · 离线核验

在当前 Skill 目录用 Python 3.10 或更高版本运行示例。工具仅从本地读取，不接入外部系统。

```sh
python3 scripts/check.py references/check.example.json
```

先人工核示例中的六个确认项，依次为线路、商品资格、合同、单位、货权与退出条件。每份文件只比较一个目的站。FFO 路径输入合同供货单价 supply_price，自营路径输入未再扣本表费用的零售净收入 retail_net。两边分别填写每售出一件卖家承担的商品、送仓、费用、广告和退损成本。pilot_units 为试销数量，upfront_per_unit 为单位前置现金，exit_loss_per_unit 是退出时每件净损失，另加一次性不可退费用。cash_limit、loss_limit 和 minimum_contribution 是本批自定约束。

## 合成案例预期

样例 FFO 单件贡献 200 日元，自营 250 日元。试销需现金 6,500，最差损失 3,600 超过 3,000，返回 HOLD，不生成交仓指令。

用自己的脱敏副本核查时保留字段类型和单位。未知金额不能填零。HOLD 表示待补资料或需复核，其他状态也不代替外部操作审批。
