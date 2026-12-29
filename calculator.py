"""計算公式都放在這裡，和畫面 (app.py) 分開，這樣公式可以單獨檢查對不對。

函式 (function) 就像一台小機器：丟數字進去，它算完用 return 把答案交出來。
"""

import math  # Python 內建的數學工具，這裡用它的「無條件進位」

# 會員免外送費的預設門檻（單位：元）。美食是 179，生鮮雜貨是 279，畫面上可以改
MEMBER_THRESHOLD = 179

# pandapro 各方案換算成「每個月」多少錢
PLANS = {
    "月繳（119 元／月）": 119,
    "半年繳（650 元／半年）": 650 / 6,
    "年繳（1,079 元／年）": 1079 / 12,
}


def topup_saving(meal, fee, threshold, topup, value):
    """湊單後淨省多少元。正數 = 省錢，負數 = 多花錢。

    meal      餐點金額 (B)
    fee       外送費 (F)
    threshold 免運門檻 (T)
    topup     湊單金額 (G)
    value     湊單品對自己的價值 (v)，0 = 完全不需要，1 = 本來就要買
    """
    # 本來就達到門檻，不需要湊，所以沒有省也沒有虧
    if meal >= threshold:
        return 0

    # 湊單真正浪費的錢，例如花 39 元買只值一半的東西，就浪費 19.5 元
    waste = topup * (1 - value)

    if meal + topup >= threshold:
        return fee - waste  # 湊到了：省下外送費，扣掉浪費的錢
    return -waste           # 沒湊到：外送費照付，還多花了錢


def topup_breakeven(fee, threshold, value):
    """餐點金額要到多少元，湊單才不虧（損益兩平）。

    value = 1 時一定省下外送費，沒有損益兩平點，所以回傳 None（代表「沒有」）。
    """
    if value >= 1:
        return None
    return threshold - fee / (1 - value)


def member_monthly_saving(per_order, orders, monthly_fee):
    """會員每月淨省 = 每單省的錢 × 每月次數 - 月費。"""
    return per_order * orders - monthly_fee


def member_breakeven_orders(per_order, monthly_fee):
    """每月至少點幾次才回本；每單沒有省到錢時回傳 None（無法回本）。"""
    if per_order <= 0:
        return None
    # ceil 是無條件進位：算出 3.97 次，就要點滿 4 次才回本
    return math.ceil(monthly_fee / per_order)


def order_total(meal, topup, delivery, platform):
    """一張訂單實際要付多少：餐點 + 湊單品 + 外送費 + 平台費。"""
    return meal + topup + delivery + platform


def monthly_total(orders, delivery, platform_total, monthly_fee):
    """一個月的外送相關花費：外送費 × 次數 + 平台費總支出 + 會員月費。"""
    return delivery * orders + platform_total + monthly_fee
