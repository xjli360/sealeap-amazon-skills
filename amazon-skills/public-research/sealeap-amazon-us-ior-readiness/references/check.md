# 美国进口申报前的主体与回执核对 · 离线核验

在当前 Skill 目录用 Python 3.10 或更高版本运行示例。工具仅从本地读取，不接入外部系统。

```sh
python3 scripts/check.py references/check.example.json
```

一份文件对应一票。filing_date 为拟申报的美国当地日期。ior 用 US、foreign、missing。ace 填 not_filed、warning、rejected、accepted 或 unknown。identity_evidence、authority_confirmed、rule_confirmed 必须来自主体、授权及当期正式文件的复核。validation 只在报关行确认符合通告列明的校验类别时填 specified_failure，其他用 no_issue、other 或 unknown。时间段为公告情景，后发正式文件不一致时停止使用本日期模型。

## 合成案例预期

例中警告不能作为通过。输出 HOLD，列出规则版本与报关行复核。即使资料齐备也只进入 BROKER_REVIEW。

用自己的脱敏副本核查时保留字段类型和单位。未知金额不能填零。HOLD 表示待补资料或需复核，其他状态也不代替外部操作审批。
