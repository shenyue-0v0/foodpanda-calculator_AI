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
    saving_per_order,
    topup_breakeven,
    topup_saving,
)

st.set_page_config(page_title="foodpanda 省錢計算機", page_icon="🛵", layout="wide")


def money(amount):
    """把數字變成好讀的文字：9.0 變 9，10.5 維持 10.5，並去掉負號。"""
    return f"{round(abs(amount), 1):,g}"


# 瀏覽器會用 User-Agent 這段文字自我介紹，手機的裡面會有 "Mobi"
is_mobile = "Mobi" in (st.context.headers.get("User-Agent") or "")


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
# 平台費 2026 年 11、12 月調漲過，本專案以舊制為準，所以只平均「舊制」的訂單
old_orders = stores[stores["平台費時期"] == "舊制"]
average_platform = round(float(old_orders["平台費"].mean()), 1)
# 只要還有店名含「測試」，就當作測試資料
is_test = bool(stores["店家"].str.contains("測試").any())


def source_note(uses_average):
    """決定圖上要寫哪一句資料說明。"""
    if not uses_average:
        return "費用為手動輸入，使用次數為情境假設"
    if is_test:
        return "【測試資料】費用不是實測，使用次數為情境假設"
    return f"費用取自實際訂單（平台費以舊制為準，外送費取 {fee_count} 筆平均），使用次數為情境假設"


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

    col1, col2, col3, col4 = st.columns(4)  # 把畫面切成四欄
    meal = col1.number_input("餐點金額（元）", min_value=0, value=140, step=1)
    fee = col2.number_input(
        "外送費（元）", min_value=0.0, value=average_fee, step=1.0, format="%.1f"
    )
    threshold = col3.number_input(
        "免運門檻（元）", min_value=1, value=MEMBER_THRESHOLD, step=1,
        disabled=status != "沒開會員，店家有免運活動",
        help="會員固定 179 元；非會員請看店家活動寫的門檻。",
    )
    if status == "已開會員":
        threshold = MEMBER_THRESHOLD

    gap = max(threshold - meal, 0)  # 還差多少元，最小是 0
    topup = col4.number_input(
        "湊單金額（元）", min_value=0, value=gap, step=1,
        help="會自動填入還差的金額；改成你實際要加的品項價格。",
    )
    value = st.slider(
        "湊單品對你值多少？（0% = 完全不需要，100% = 本來就要買）",
        0, 100, 0, step=10, format="%d%%",
    ) / 100

    # 依照情況決定結論
    if not has_free_delivery:
        st.error("# 不要湊，湊了也不會免運")
        st.write(f"湊單會白白多花 {money(topup * (1 - value))} 元，外送費還是要付。")
    elif meal >= threshold:
        st.success("# 不用湊，已經免運了")
    elif meal + topup < threshold:
        st.error(f"# 還沒免運，再差 {threshold - meal - topup} 元")
        st.write(f"只湊這樣會多花 {money(topup * (1 - value))} 元，外送費還是要付。")
    else:
        saving = topup_saving(meal, fee, threshold, topup, value)
        if saving > 0:
            st.success(f"# 可以湊，會省 {money(saving)} 元")
        elif saving < 0:
            st.error(f"# 不要湊，會多花 {money(saving)} 元")
        else:
            st.info("# 剛好打平，湊不湊都一樣")
        st.write(
            f"省下外送費 {money(fee)} 元，"
            f"湊單浪費 {topup} ×（1 - {value:.0%}）= {money(topup * (1 - value))} 元"
        )

    if has_free_delivery and meal < threshold:
        breakeven_meal = topup_breakeven(fee, threshold, value)
        if breakeven_meal is None:
            st.write("湊單品本來就要買，所以湊到門檻一定省下外送費。")
        else:
            st.write(f"剛好湊到門檻時，餐點金額超過 **{money(max(breakeven_meal, 0))} 元** 才划算。")

    st.info(
        "**平台費呢？** 湊不湊都要付，所以比較時當作一樣，沒有列入。"
        "實際上訂單金額變高，平台費可能多幾元，湊單會再不划算一點。"
    )

    show_chart(charts.topup_chart(fee, source_note(fee == average_fee)), "圖1_湊單損益兩平")

# ---------- 分頁 2：會員 ----------
with tab_member:
    plan_name = st.radio("方案", list(PLANS), horizontal=True)
    monthly_fee = PLANS[plan_name]

    col1, col2, col3, col4 = st.columns(4)
    orders = col1.number_input("每月達 179 元的訂單數（次）", min_value=0, value=4, step=1)
    member_fee = col2.number_input(
        "平均外送費（元）", min_value=0.0, value=average_fee, step=1.0, format="%.1f"
    )
    platform_normal = col3.number_input(
        "非會員平台費（元）", min_value=0.0, value=average_platform, step=1.0, format="%.1f"
    )
    platform_member = col4.number_input(
        "會員平台費（元）", min_value=0.0, value=platform_normal, step=1.0, format="%.1f",
        help="預設和非會員相同，會低估會員省的錢，是保守算法。",
    )

    per_order = round(saving_per_order(member_fee, platform_normal, platform_member), 1)
    monthly_saving = member_monthly_saving(per_order, orders, monthly_fee)
    breakeven = member_breakeven_orders(per_order, monthly_fee)

    if breakeven is None:
        st.error("# 不要開，無法回本")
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

    # 平台費說明：會員和非會員都要付，真正影響結果的是兩者的差額
    platform_gap = round(platform_normal - platform_member, 1)
    if platform_gap == 0:
        gap_text = "目前沒有會員價的資料，先假設兩者相同，差額是 0 元，所以可能低估會員省的錢。"
    elif platform_gap > 0:
        gap_text = f"會員每單少付 {money(platform_gap)} 元，已經算進每單省的錢。"
    else:
        gap_text = f"會員每單多付 {money(platform_gap)} 元，已經從每單省的錢扣掉。"
    st.info(
        f"**平台費呢？** 會員和非會員都要付，只計算差額："
        f"{money(platform_normal)} - {money(platform_member)}。{gap_text}"
    )

    uses_average = member_fee == average_fee and platform_normal == platform_member
    show_chart(
        charts.member_chart(per_order, monthly_fee, plan_name, source_note(uses_average)),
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
        "- 平台費以 2026 年 11、12 月調漲前的舊制為準，不代表現在的費用。\n"
        "- 不計折扣碼、信用卡回饋，並假設湊單不影響平台費。\n"
        "- 已開會員者的月費已經付了，所以單筆湊單不再扣月費。\n"
        "- pandapro 費率為媒體整理："
        "[SOGI](https://www.sogi.com.tw/articles/foodpanda/6270113)、"
        "[數位時代](https://www.bnext.com.tw/article/93002/foodpanda-platform-fee-increase-2026)"
    )
