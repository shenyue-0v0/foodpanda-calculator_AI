"""驗算：拿事先算好的答案，檢查 calculator.py 有沒有算對。

執行方式：python test_calculator.py
"""

from calculator import (
    PLANS,
    member_breakeven_orders,
    member_monthly_saving,
    monthly_total,
    order_total,
    topup_breakeven,
    topup_saving,
)

# 依序取出三種方案換算後的每月費用
monthly, half_year, yearly = PLANS.values()

# 每一列是：(情境說明, 程式算出來的, 預期答案)
cases = [
    ("湊單 v=0", topup_saving(140, 30, 179, 39, 0), -9),
    ("湊單 v=0.5", topup_saving(140, 30, 179, 39, 0.5), 10.5),
    ("損益兩平金額 v=0", topup_breakeven(30, 179, 0), 149),
    ("損益兩平金額 v=0.5", topup_breakeven(30, 179, 0.5), 119),
    ("月繳回本次數", member_breakeven_orders(30, monthly), 4),
    ("半年繳回本次數", member_breakeven_orders(30, half_year), 4),
    ("年繳回本次數", member_breakeven_orders(30, yearly), 3),
    ("月繳，每月 2 次", member_monthly_saving(30, 2, monthly), -59),
    ("月繳，每月 4 次", member_monthly_saving(30, 4, monthly), 1),
    ("月繳，每月 20 次", member_monthly_saving(30, 20, monthly), 481),
    ("每單省 0 元，無法回本", member_breakeven_orders(0, monthly), None),
    # 以下是特殊情況
    ("已達門檻，不用湊", topup_saving(200, 30, 179, 0, 0), 0),
    ("湊了仍未達門檻", topup_saving(100, 30, 179, 20, 0.5), -10),
    ("v=1 一定省下外送費", topup_saving(140, 30, 179, 39, 1), 30),
    ("v=1 沒有損益兩平點", topup_breakeven(30, 179, 1), None),
    # 加上平台費後的總額（每單 21 元，4 次共 84 元）
    ("不湊的總額", order_total(140, 0, 30, 21), 191),
    ("湊到 179 元的總額", order_total(140, 39, 0, 21), 200),
    ("沒開會員，每月 4 次", monthly_total(4, 30, 84, 0), 204),
    ("有開會員，每月 4 次", monthly_total(4, 0, 84, 119), 203),
]

failed = 0
for name, actual, expected in cases:  # 用 for 迴圈 (loop) 逐一檢查每個情境
    ok = actual == expected
    if not ok:
        failed += 1
    print("通過" if ok else "失敗", "|", name, "| 算出", actual, "| 預期", expected)

print(f"\n共 {len(cases)} 項，失敗 {failed} 項")

# 有任何一項失敗，就用錯誤狀態結束程式
if failed:
    raise SystemExit(1)
