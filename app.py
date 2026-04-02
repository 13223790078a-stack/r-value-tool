import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime

st.set_page_config(page_title="R值分析工具", layout="wide")
st.title("📊 R值分析 + 优质客户判定工具")
st.markdown("**建联前充值分层 + 充提差≥60% 且 最后登录在上传当天前3日内 = 优质客户**")

uploaded_file = st.file_uploader("拖拽或点击上传 CSV 文件", type=["csv"])

if uploaded_file is not None:
    # 读取文件
    try:
        df = pd.read_csv(uploaded_file, encoding='gbk')
    except:
        try:
            df = pd.read_csv(uploaded_file, encoding='gb18030')
        except:
            df = pd.read_csv(uploaded_file, encoding='utf-8-sig')

    st.success(f"✅ 文件读取成功！共 {len(df):,} 行数据")

    # ====================== 列名 ======================
    id_col = "用户ID"
    leader_col = "负责人"
    recharge_before_col = "建联前充值"
    recharge_total_col = "累计充值金额"
    recharge_diff_col = "累计充提差"
    last_login_col = "最后登录时间"

    # ====================== 处理日期 ======================
    today = datetime.now().date()

    df[last_login_col] = pd.to_datetime(df[last_login_col], errors='coerce', format='mixed')
    df["最后登录日期"] = df[last_login_col].dt.date

    df["是否3日内登录"] = df["最后登录日期"].apply(
        lambda x: (today - x).days <= 3 if pd.notna(x) else False
    )

    # 计算 R 值
    def get_r_tier(amt):
        if pd.isna(amt):
            return "未知"
        elif amt <= 500:
            return "小R"
        elif amt <= 3000:
            return "中R"
        else:
            return "大R"

    df["R值"] = df[recharge_before_col].apply(get_r_tier)

    # 计算充提差百分比
    df["充提差百分比_raw"] = df[recharge_diff_col] / df[recharge_total_col].replace(0, pd.NA)

    # 优质客户判定
    df["是否优质_raw"] = (df["充提差百分比_raw"] >= 0.60) & df["是否3日内登录"]

    # 去重
    df_dedup = df.drop_duplicates(subset=[id_col], keep='last')

    # ====================== 友好显示格式 ======================
    df_display = df_dedup.copy()
    df_display["充提差百分比"] = df_display["充提差百分比_raw"].apply(
        lambda x: f"{x*100:.1f}%" if pd.notna(x) else "—"
    )
    df_display["是否优质"] = df_display["是否优质_raw"].map({True: "是", False: "否"})

    # ====================== 分层统计汇总表（恢复你想要的样式） ======================
    st.subheader("📈 分层统计汇总表")

    summary = df_dedup.groupby(["R值", leader_col]).agg({
        id_col: "count",
        "是否优质_raw": ["sum", "mean"]
    }).round(4)

    summary.columns = ["用户数", "优质客户数量", "优质客户率"]
    summary = summary.reset_index()

    st.dataframe(summary.style.format({
        "用户数": "{:,.0f}",
        "优质客户数量": "{:,.0f}",
        "优质客户率": "{:.1%}"
    }), use_container_width=True)

    # ====================== 用户明细表 ======================
    st.subheader("🔍 用户明细表")

    detail_cols = [leader_col, id_col, "R值", recharge_before_col, recharge_total_col,
                   recharge_diff_col, "充提差百分比", "最后登录日期", "是否优质"]

    st.dataframe(df_display[detail_cols], use_container_width=True, height=700)

    # ====================== 下载 Excel（只保留实用列） ======================
    df_download = df_dedup.copy()
    df_download["充提差百分比"] = df_download["充提差百分比_raw"].apply(
        lambda x: f"{x*100:.1f}%" if pd.notna(x) else "—"
    )
    df_download["是否优质"] = df_download["是否优质_raw"].map({True: "是", False: "否"})

    download_cols = [leader_col, id_col, "R值", recharge_before_col, recharge_total_col,
                     recharge_diff_col, "充提差百分比", "最后登录日期", "是否优质"]

    df_download = df_download[download_cols]

    output = BytesIO()
    df_download.to_excel(output, index=False)
    st.download_button(
        "📥 下载完整明细表 (Excel)",
        output.getvalue(),
        "R值_优质客户分析明细.xlsx"
    )

    st.info(f"当前系统日期：{today} | 优质判定：充提差≥60% + 最后登录在最近3天内")

else:
    st.info("👆 请拖拽你的 CSV 文件开始处理")