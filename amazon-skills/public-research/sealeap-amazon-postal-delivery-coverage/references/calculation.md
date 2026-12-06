# 离线计算输入

scope 字段由顶层 market、asin、offer、membership、quantity 确定；每条观测重复实际条件，以便发现报价等变化。observed_local 带当地 UTC 偏移，earliest 和 latest 按当地日期填写；status 可为 promised、unavailable、unknown。每个窗口同一邮区一行，未测可省略。阈值以当地日期差计。

[合成输入](input.example.json)可直接交给[计算脚本](../scripts/coverage.py)。在包目录运行：

    python3 scripts/coverage.py references/input.example.json

输出到标准输出。输入错误返回非零退出码，不更改账户。
