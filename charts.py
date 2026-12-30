"""四張圖表的畫法。每個函式收數字、回傳一張 plotly 圖 (figure)。"""

import plotly.graph_objects as go

from calculator import (
    member_breakeven_orders,
    member_monthly_saving,
    topup_breakeven,
    topup_saving,
)

# 顏色（# 開頭的是色碼）
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#ec4647"
INK, GRAY, GRID = "#191919", "#666666", "#e7e7e7"


def apply_style(fig, title, x_title, y_title, note):
    """四張圖共用的外觀：白底、中文字型、標題，以及左下角的資料說明。"""
    fig.update_layout(
        title={"text": title, "font": {"size": 22}},
        font={"family": "Microsoft JhengHei, sans-serif", "size": 16, "color": INK},
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=520,
        margin={"l": 80, "r": 40, "t": 100, "b": 110},
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
    )
    fig.update_xaxes(title=x_title, gridcolor=GRID, zeroline=False)
    fig.update_yaxes(title=y_title, gridcolor=GRID, zeroline=False)
    # 說明直接寫在圖裡，下載成 PNG 後也會跟著走
    fig.add_annotation(
        text=note, xref="paper", yref="paper", x=0, y=0, yshift=-75,
        xanchor="left", yanchor="top", showarrow=False,
        font={"size": 13, "color": GRAY},
    )
    return fig


def topup_chart(fee, threshold, who, note):
    """圖 1：離門檻 99 元到 1 元之間，湊到剛好達門檻會省還是虧。

    門檻 179 元時，X 軸是 80 到 178 元；門檻 279 元時，是 180 到 278 元。
    """
    fig = go.Figure()
    first, last = max(threshold - 99, 0), threshold - 1
    meals = list(range(first, last + 1))  # range 不含最後一個數字，所以要加 1

    for value, color in [(0, BLUE), (0.5, ORANGE), (1, AQUA)]:
        savings = [
            topup_saving(b, fee, threshold, threshold - b, value)
            for b in meals
        ]
        name = f"湊單品價值 {value:.0%}"
        fig.add_scatter(
            x=meals, y=savings, mode="lines", name=name,
            line={"color": color, "width": 3},
            hovertemplate="金額 %{x} 元，淨省 %{y:.1f} 元",
        )
        # 在線的左端直接標名字，不必靠顏色分辨
        fig.add_annotation(
            x=first, y=savings[0], text=f"{value:.0%}", showarrow=False,
            xanchor="left", yshift=-16,
        )
        # 標出損益兩平點（剛好不賺不賠的地方）
        point = topup_breakeven(fee, threshold, value)
        if point is not None and first <= point <= last:
            fig.add_scatter(
                x=[point], y=[0], mode="markers+text", showlegend=False,
                marker={"color": color, "size": 12, "line": {"color": "white", "width": 2}},
                text=[f"{round(point, 1):g} 元"], textposition="bottom right",
                hovertemplate="損益兩平：%{x:.1f} 元<extra></extra>",
            )

    fig.add_hline(y=0, line_color=INK, line_width=1.5)  # Y=0：上面是省，下面是虧
    fig.update_layout(hovermode="x unified")
    return apply_style(
        fig, f"湊到 {threshold} 元划算嗎？（外送費 {fee:g} 元，適用{who}）",
        "金額（元）", "淨省（元）", note,
    )


def member_chart(per_order, monthly_fee, plan_name, note):
    """圖 2：每月點幾次，會員才回本。"""
    breakeven = member_breakeven_orders(per_order, monthly_fee)
    # 回本點如果超過 20 次，就把圖拉長一點，但最多畫到 60 次
    last = min(max(20, (breakeven or 0) + 2), 60)
    orders = list(range(0, last + 1))
    savings = [member_monthly_saving(per_order, n, monthly_fee) for n in orders]

    fig = go.Figure()
    fig.add_scatter(
        x=orders, y=savings, mode="lines", showlegend=False,
        line={"color": BLUE, "width": 3},
        hovertemplate="每月 %{x} 次，淨省 %{y:.0f} 元<extra></extra>",
    )
    if breakeven is not None and breakeven <= last:
        fig.add_scatter(
            x=[breakeven], y=[savings[breakeven]], mode="markers+text", showlegend=False,
            marker={"color": BLUE, "size": 14, "line": {"color": "white", "width": 2}},
            text=[f"第 {breakeven} 次回本"], textposition="bottom right",
            hoverinfo="skip",
        )
    fig.add_hline(y=0, line_color=INK, line_width=1.5)
    return apply_style(
        fig, f"每月點幾次，會員才回本？<br><sup>{plan_name}，每單省 {per_order:g} 元</sup>",
        "每月達門檻訂單數（次）", "每月淨省（元）", note,
    )


def people_chart(average_fee, monthly_fee, plan_name, note):
    """圖 3：每月點 2、4、20 次的三種人比較。"""
    people = {"偶爾點<br>每月 2 次": 2, "每週點<br>每月 4 次": 4, "常常點<br>每月 20 次": 20}
    savings = [member_monthly_saving(average_fee, n, monthly_fee) for n in people.values()]

    fig = go.Figure(
        go.Bar(
            x=list(people.keys()), y=savings, width=0.45,
            marker_color=[BLUE if s >= 0 else RED for s in savings],  # 省是藍色，虧是紅色
            text=[f"{round(s, 1):+g} 元" for s in savings], textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>淨省 %{y:.0f} 元<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_color=INK, line_width=1.5)
    return apply_style(
        fig, f"三種人開會員，每月淨省多少？<br><sup>{plan_name}，平均外送費 {average_fee:g} 元</sup>",
        "", "每月淨省（元）", note,
    )


def heatmap_chart(monthly_fee, plan_name):
    """圖 4：每單省多少 × 每月幾次的所有組合。"""
    orders = list(range(1, 21))
    per_orders = list(range(5, 65, 5))
    # 外層每一列是一種「每單省」，內層每一格是一種「次數」
    grid = [[member_monthly_saving(s, n, monthly_fee) for n in orders] for s in per_orders]

    fig = go.Figure(
        go.Heatmap(
            x=orders, y=per_orders, z=grid, zmid=0, xgap=2, ygap=2,
            colorscale=[[0, RED], [0.5, "#efefef"], [1, BLUE]],  # 紅 = 虧，灰 = 打平，藍 = 省
            colorbar={"title": "淨省（元）"},
            hovertemplate="每月 %{x} 次、每單省 %{y} 元<br>淨省 %{z:.0f} 元<extra></extra>",
        )
    )
    return apply_style(
        fig, f"所有組合一次看（紅色虧、藍色省）<br><sup>{plan_name}</sup>",
        "每月達門檻訂單數（次）", "每單省（元）", "兩個軸都是情境假設，不是實測資料",
    )


def make_compact(fig):
    """手機版排版：螢幕窄，所以縮小字和邊界，並把太長的文字換行（<br> 就是換行）。"""
    title = fig.layout.title.text.replace("？（", "？<br><sup>（")
    fig.update_layout(
        title={"text": title, "font": {"size": 17}, "x": 0.03, "xanchor": "left"},
        font={"size": 12},
        height=430,
        margin={"l": 50, "r": 35, "t": 95, "b": 105},
        dragmode=False,  # 關掉拖曳縮放，手指滑過圖表時才能正常捲動頁面
        showlegend=False,  # 圖例在窄螢幕會折行、壓到副標題，所以改成把名字寫在線旁邊
        hoverlabel={"font": {"size": 11}},  # 點圖表時跳出的資訊框，字縮小一點
    )
    for trace in fig.data:
        if trace.name:
            # 資訊框每行只留「0%：-71.1 元」，框變窄才不會蓋住整張圖
            trace.name = trace.name.replace("湊單品價值 ", "")
            trace.hovertemplate = "%{y:.1f} 元"
        if trace.type == "scatter" and trace.mode == "markers+text":
            trace.cliponaxis = False  # 點靠近右邊界時，數字不要被切掉
            if trace.marker.color == ORANGE:
                trace.textposition = "top left"  # 放左上方，才不會壓到藍線
        if trace.type == "heatmap":
            trace.colorbar.update(title="元", thickness=10)
    # 沒有圖例了，所以線旁邊的「0%」要寫完整，才知道是什麼的 0%
    for label in fig.layout.annotations[:-1]:
        if label.text == "100%":
            label.yshift = 12  # 綠線的名字移到線上方，下面的空間留給損益兩平點的數字
        label.text = f"湊單品價值 {label.text}"
        label.update(bgcolor="white", borderpad=0)  # 加白底，剛好疊到 0 的黑線時也看得清楚
    # 最後一個 annotation 是 apply_style 加的資料說明
    note = fig.layout.annotations[-1]
    note.update(text=note.text.replace("，使用", "，<br>使用"), align="left",
                font={"size": 10}, xshift=-35, yshift=-55)
    return fig
