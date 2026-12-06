---
name: sealeap-amazon-catalog-contribution-audit
description: "对齐 Amazon SC 与 VC 的标题、Style 等字段提交回执、目录值与买家页，定位品牌贡献冲突，整理支持工单。"
metadata:
  verified_at: "2026-12-06"
---

# Amazon 目录字段贡献与控制权争议核查

对齐 Amazon SC 与 VC 的标题、Style 等字段提交回执、目录值与买家页，定位品牌贡献冲突，整理支持工单。

## 使用方法

输入站点和 ASIN、字段及语言、SC/VC 账号角色、品牌权限、提交值和处理报告、目录返回值、前台截图时间、既有工单。

1. 以 ASIN × marketplace × 属性 × 语言固定一行，保留 SC 与 VC 每次提交的身份、时间、对象、旧值、新值和处理结果。无法访问旧账号则显式标记。
2. 将账户提交的 listing、Amazon 目录选中值和买家页面分别回读。区分提交被拒、已接受但尚待确认最终处理或贡献选择、已生效但页面未同步及权限未知。
3. 核对字段类型、变体关系、品牌主体及站点。向有对应权限的支持渠道提交最小证据包，请其核查贡献冲突；只记录支持确认的结论。
4. 按工单承诺时间复查同字段和同站点，保留复现时间线。重复写入会掩盖是哪次提交生效。模块化标题按目标语言分别核 item_name 和 title_differentiation，不把前台拼接展示整段与单属性比较。

ACCEPTED 只证明通过同步校验。用同一 SKU、站点回读 getListingsItem 的 issues 和 attributes，检查后续处理错误，再比较目录与前台。缺少后台确认时，贡献优先级仍为未知。

## 交付与复核

按 [工作表与合成演练](references/playbook.md) 交付 站点／ASIN／字段、SC 值／回执、VC 值／回执、目录值、前台值、根因状态、下一证据。

API 可读取自身 listing 或目录字段，但不保证显示其他账号的身份或贡献优先级。没有授权就用已脱敏的导出。

只读取本次已获授权的数据，保留缺口。核查证据范围见 [公开依据](references/evidence.md)。
