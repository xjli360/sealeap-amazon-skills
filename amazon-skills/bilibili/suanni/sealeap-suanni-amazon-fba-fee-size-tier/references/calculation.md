# 离线计算输入

每行只含一个 SKU、市场和币种。old_fees、new_fees 各填已核对费率版本并归为每件的费用，未取得的费用不能填零。other_variable_cost 为二者之外的成本。ad_sales_basis 为同口径每件归因销售基数。程序计算情景，不自动选费卡或判断豁免。

[合成输入](input.example.json)可直接交给[计算脚本](../scripts/fee_scenarios.py)。在包目录运行：

    python3 scripts/fee_scenarios.py references/input.example.json

输出到标准输出。输入错误返回非零退出码，不更改账户。
