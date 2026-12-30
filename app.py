"""計算機的畫面。啟動方式：python -m streamlit run app.py

Streamlit 的運作方式：每次你改一個輸入框，它就把這個檔案從頭到尾重跑一次，
所以畫面上的結論和圖表會自動更新。
"""

from pathlib import Path

import pandas as pd      # 讀取表格資料
import streamlit as st   # 做網頁畫面

import charts
from calculator import (
    MEMBER_THRESHOLD,
    PLANS,
    member_breakeven_orders,
    member_monthly_saving,
    monthly_total,
    order_total,
    topup_breakeven,
    topup_saving,
)

st.set_page_config(page_title="foodpanda 省錢計算機", page_icon="🛵", layout="wide")


def money(amount):
    """把數字變成好讀的文字：9.0 變 9，10.5 維持 10.5，並去掉負號。"""
    return f"{round(abs(amount), 1):,g}"


# 瀏覽器會用 User-Agent 這段文字自我介紹，手機的裡面會有 "Mobi"
is_mobile = "Mobi" in (st.context.headers.get("User-Agent") or "")


def show_platform(amount):
    """平台費有填就顯示金額，沒填（0）就顯示「未填」，不替使用者估算。"""
    return money(amount) if amount else "未填"


PLATFORM_NOTE = (
    "平台費：沒有查到官方公布的計算方式，所以不估算。"
    "照帳單填上實際金額，只會加進總額，不影響結論。"
)


def show_chart(fig, filename):
    """顯示圖表。電腦版按圖右上角的相機圖示就能下載 PNG；手機版隱藏工具列。"""
    if is_mobile:
        fig = charts.make_compact(fig)
    st.plotly_chart(
        fig,
        theme=None,  # 不套用 Streamlit 的配色，讓下載的圖和畫面一樣
        width="stretch",
        key=filename,
        config={
            "displayModeBar": not is_mobile,
            "displaylogo": False,
            "toImageButtonOptions": {"format": "png", "filename": filename, "scale": 2},
        },
    )


# ---------- 讀取店家資料 ----------
stores = pd.read_csv(Path(__file__).parent / "stores.csv", encoding="utf-8-sig")
# mean 是平均；外送費留空（免運、看不到原價）的訂單會自動跳過，不會當成 0 元
average_fee = round(float(stores["外送費"].mean()), 1)
fee_count = int(stores["外送費"].count())  # 有幾筆看得到外送費
# 只要還有店名含「測試」，就當作測試資料
is_test = bool(stores["店家"].str.contains("測試").any())


def source_note(uses_average):
    """決定圖上要寫哪一句資料說明。"""
    if not uses_average:
        return "費用為手動輸入，使用次數為情境假設"
    if is_test:
        return "【測試資料】費用不是實測，使用次數為情境假設"
    return f"外送費為 {fee_count} 筆實際訂單的平均，使用次數為情境假設"


# ---------- 標題 ----------
st.title("為了省外送費，你其實多花了多少？")
if is_test:
    st.warning("目前使用【測試資料】，預設費用不是實測結果，不能放進報告。", icon="⚠️")

tab_topup, tab_member = st.tabs(["這一單要不要湊", "要不要開會員"])

# ---------- 分頁 1：湊單 ----------
with tab_topup:
    status = st.radio(
        "你的情況",
        ["已開會員", "沒開會員，店家有免運活動", "沒開會員，也沒有活動"],
        horizontal=True,
    )
    has_free_delivery = status != "沒開會員，也沒有活動"

    col1, col2, col3, col4, col5 = st.columns(5)  # 把畫面切成五欄
    meal = col1.number_input("金額（元）", min_value=0, value=0, step=1)
    fee = col2.number_input(
        "外送費（元）", min_value=0.0, value=0.0, step=1.0, format="%.1f"
    )
    threshold = col3.number_input(
        "免運門檻（元）", min_value=1, value=MEMBER_THRESHOLD, step=1,
        disabled=not has_free_delivery,  # 沒有免運可用時，門檻沒有意義，所以鎖住
        key=f"threshold_{status}",       # 切換情況時，門檻會回到預設值
        help="會員：美食填 179，生鮮雜貨填 279。非會員請看店家活動寫的門檻。",
    )

    # 還差多少元，最小是 0；金額還沒填（0）時也先顯示 0
    gap = max(threshold - meal, 0) if meal else 0
    topup = col4.number_input(
        "湊單金額（元）", min_value=0, value=gap, step=1,
        help="會自動填入還差的金額；改成你實際要加的品項價格。",
    )
    platform_fee = col5.number_input(
        "平台費（選填，不影響結論）", min_value=0.0, value=0.0, step=1.0, format="%.1f",
        help="請照結帳頁上的金額填。湊不湊都要付，所以不影響結論。",
    )
    value = st.slider(
        "湊單品對你值多少？（0% = 完全不需要，100% = 本來就要買）",
        0, 100, 0, step=10, format="%d%%",
    ) / 100

    # 依照情況決定結論；需要的數字還是 0 時，先提醒使用者填，不急著下結論
    if meal == 0:
        st.info("# 請先填入金額和外送費")
    elif not has_free_delivery:
        st.error("# 不要湊，湊了也不會免運")
        st.write(f"湊單會白白多花 {money(topup * (1 - value))} 元，外送費還是要付。")
    elif meal >= threshold:
        st.success("# 不用湊，已經免運了")
    elif meal + topup < threshold:
        st.error(f"# 還沒免運，再差 {threshold - meal - topup} 元")
        st.write(f"只湊這樣會多花 {money(topup * (1 - value))} 元，外送費還是要付。")
    elif fee == 0:
        st.info("# 請再填入外送費")
    else:
        saving = topup_saving(meal, fee, threshold, topup, value)
        if saving > 0:
            st.success(f"# 可以湊，會省 {money(saving)} 元")
        elif saving < 0:
            st.error(f"# 不要湊，會多花 {money(saving)} 元")
        else:
            st.info("# 剛好打平，湊不湊都一樣")

    if has_free_delivery and 0 < meal < threshold and fee > 0:
        breakeven_meal = topup_breakeven(fee, threshold, value)
        if breakeven_meal is None:
            st.write("湊單品本來就要買，所以湊到門檻一定省下外送費。")
        else:
            st.write(f"剛好湊到門檻時，原本金額超過 **{money(max(breakeven_meal, 0))} 元** 才划算。")

    # 把兩種選擇的每一項費用列出來比較
    delivery_before = 0 if has_free_delivery and meal >= threshold else fee
    delivery_after = 0 if has_free_delivery and meal + topup >= threshold else fee
    total_before = order_total(meal, 0, delivery_before, platform_fee)
    total_after = order_total(meal, topup, delivery_after, platform_fee)
    worth = topup * value  # 湊單品對你真正有用的價值
    st.markdown(
        f"""
| 費用（元） | 不湊 | 湊單 |
|---|---|---|
| 原本的金額 | {money(meal)} | {money(meal)} |
| 湊單品 | 0 | {money(topup)} |
| 外送費 | {money(delivery_before)} | {money(delivery_after)} |
| 平台費 | {show_platform(platform_fee)} | {show_platform(platform_fee)} |
| **{"總額（未含平台費）" if not platform_fee else "實付總額"}** | **{money(total_before)}** | **{money(total_after)}** |
| 扣掉湊單品對你的價值 | 0 | {"-" if worth else ""}{money(worth)} |
| **真正的花費** | **{money(total_before)}** | **{money(total_after - worth)}** |
"""
    )

    who = "店家有免運活動" if status == "沒開會員，店家有免運活動" else "已開會員者"
    st.caption(PLATFORM_NOTE)

    # 外送費還沒填（0）時，圖表先用訂單平均外送費來畫，才不會是一張沒有意義的圖
    chart_fee = fee or average_fee
    show_chart(
        charts.topup_chart(chart_fee, threshold, who, source_note(chart_fee == average_fee)),
        "圖1_湊單損益兩平",
    )

# ---------- 分頁 2：會員 ----------
with tab_member:
    plan_name = st.radio("方案", list(PLANS), horizontal=True)
    monthly_fee = PLANS[plan_name]

    col1, col2, col3 = st.columns(3)
    orders = col1.number_input(
        "每月達免運門檻的訂單數（次）", min_value=0, value=0, step=1,
        help="美食滿 179 元、生鮮雜貨滿 279 元才算一次。",
    )
    member_fee = col2.number_input(
        "平均外送費（元）", min_value=0.0, value=0.0, step=1.0, format="%.1f"
    )
    platform_total = col3.number_input(
        "每月平台費總支出（選填，不影響結論）", min_value=0.0, value=0.0, step=1.0, format="%.1f",
        help="把這個月每張帳單的平台費加起來。有沒有開會員都要付，所以不影響結論。",
    )

    per_order = member_fee  # 會員每單省下的就是外送費
    monthly_saving = member_monthly_saving(per_order, orders, monthly_fee)
    breakeven = member_breakeven_orders(per_order, monthly_fee)

    if orders == 0 or member_fee == 0:
        st.info("# 請先填入每月訂單數和平均外送費")
    elif monthly_saving > 0:
        st.success(f"# 可以開，每月省 {money(monthly_saving)} 元")
    elif monthly_saving < 0:
        st.error(f"# 不要開，每月多花 {money(monthly_saving)} 元")
    else:
        st.info("# 剛好打平，開不開都一樣")

    if breakeven is not None:
        st.write(
            f"每單省 {money(per_order)} 元，月費換算 {money(monthly_fee)} 元，"
            f"每月至少點 **{breakeven} 次** 才回本。"
        )

    # 把一個月的每一項費用列出來比較（商品的錢兩邊一樣，所以不列）
    total_normal = monthly_total(orders, member_fee, platform_total, 0)
    total_member = monthly_total(orders, 0, platform_total, monthly_fee)
    st.markdown(
        f"""
| 每月 {orders} 次的費用（元） | 沒開會員 | 有開會員 |
|---|---|---|
| 外送費 | {money(member_fee)} × {orders} = {money(member_fee * orders)} | 0（免費） |
| 平台費總支出 | {show_platform(platform_total)} | {show_platform(platform_total)} |
| 會員月費 | 0 | {money(monthly_fee)} |
| **{"合計（未含平台費）" if not platform_total else "合計"}** | **{money(total_normal)}** | **{money(total_member)}** |
"""
    )
    st.caption(PLATFORM_NOTE)

    chart_fee = member_fee or average_fee  # 還沒填（0）時，同樣先用平均外送費畫圖
    show_chart(
        charts.member_chart(chart_fee, monthly_fee, plan_name, source_note(chart_fee == average_fee)),
        "圖2_會員回本",
    )
    show_chart(
        charts.people_chart(average_fee, monthly_fee, plan_name, source_note(True)),
        "圖3_三種人比較",
    )
    show_chart(charts.heatmap_chart(monthly_fee, plan_name), "圖4_熱力圖")

# ---------- 頁尾 ----------
with st.expander("資料來源與計算假設"):
    st.write("**測試資料**" if is_test else f"**{len(stores)} 筆訂單紀錄，其中 {fee_count} 筆看得到外送費**")
    st.dataframe(stores, hide_index=True)
    st.markdown(
        "- 平台費沒有查到官方公布的計算方式，所以不估算；計算時當作兩邊付一樣多，不影響結論。\n"
        "- 不計折扣碼、信用卡回饋，使用次數為情境假設。\n"
        "- 已開會員者的月費已經付了，所以單筆湊單不再扣月費。\n"
        "- pandapro 費率為媒體整理："
        "[SOGI](https://www.sogi.com.tw/articles/foodpanda/6270113)、"
        "[數位時代](https://www.bnext.com.tw/article/93002/foodpanda-platform-fee-increase-2026)"
    )
