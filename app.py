import io
import os

import pandas as pd
import streamlit as st
from matplotlib import pyplot as plt


st.set_page_config(page_title="연령별 인구 시각화", layout="wide")


def set_korean_font():
    plt.rcParams["font.sans-serif"] = ["Malgun Gothic", "AppleGothic", "NanumGothic", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


@st.cache_data(show_spinner=False)
def read_cp949(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        return pd.DataFrame()
    return pd.read_csv(path, encoding="cp949", dtype=str, engine="python", errors="ignore")


def find_region_col(cols):
    keys = ["행정구역", "행정구역별", "시도", "시군구", "자치구", "구분", "지역"]
    for key in keys:
        for c in cols:
            if key in c:
                return c
    return cols[0]


def to_int(text):
    if text is None:
        return None
    s = str(text).strip().replace(",", "")
    digits = "".join(ch for ch in s if ch.isdigit())
    if digits == "":
        return None
    return int(digits)


def get_age_and_gender(col):
    name = str(col)
    gender = None
    if "남" in name:
        gender = "남"
    if "여" in name:
        gender = "여"
    if "100세" in name:
        return 100, gender
    age = None
    for token in name.split("_"):
        if token.endswith("세"):
            num = "".join(ch for ch in token if ch.isdigit())
            if num != "":
                age = int(num)
    if age is None and name.endswith("세"):
        num = "".join(ch for ch in name if ch.isdigit())
        if num != "":
            age = int(num)
    return age, gender


def tidy_gender(df_raw: pd.DataFrame) -> pd.DataFrame:
    if df_raw.empty:
        return df_raw
    region_col = find_region_col(list(df_raw.columns))
    rows = []
    for _, r in df_raw.iterrows():
        region = str(r.get(region_col, "")).strip()
        for col in df_raw.columns:
            if col == region_col:
                continue
            age, gender = get_age_and_gender(col)
            if age is None:
                continue
            val = to_int(r.get(col))
            if val is None:
                continue
            rows.append({"지역": region, "연령": age, "성별": gender if gender else "계", "인구": val})
    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["지역", "성별", "연령"]).reset_index(drop=True)
    return out


def tidy_total(df_raw: pd.DataFrame) -> pd.DataFrame:
    if df_raw.empty:
        return df_raw
    region_col = find_region_col(list(df_raw.columns))
    rows = []
    for _, r in df_raw.iterrows():
        region = str(r.get(region_col, "")).strip()
        for col in df_raw.columns:
            if col == region_col:
                continue
            age, _ = get_age_and_gender(col)
            if age is None:
                continue
            val = to_int(r.get(col))
            if val is None:
                continue
            rows.append({"지역": region, "연령": age, "성별": "계", "인구": val})
    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["지역", "연령"]).reset_index(drop=True)
    return out


def pyramid(fig_df: pd.DataFrame, region: str, a_min: int, a_max: int):
    data = fig_df[(fig_df["지역"] == region) & (fig_df["연령"].between(a_min, a_max))]
    if data.empty:
        fig, ax = plt.subplots(figsize=(7, 7))
        ax.text(0.5, 0.5, "데이터가 없습니다", ha="center", va="center")
        ax.axis("off")
        return fig
    males = data[data["성별"] == "남"]
    females = data[data["성별"] == "여"]
    if males.empty or females.empty:
        agg = data.groupby("연령", as_index=False)["인구"].sum()
        fig, ax = plt.subplots(figsize=(8, 8))
        ax.barh(agg["연령"], agg["인구"], color="#5B8FF9")
        ax.set_title(f"{region} 연령 분포 (성별 정보 없음)")
        ax.set_xlabel("인구수")
        ax.set_ylabel("연령")
        ax.invert_yaxis()
        return fig
    age_idx = list(range(a_min, a_max + 1))
    m = males.set_index("연령")["인구"].reindex(age_idx, fill_value=0).values
    f = females.set_index("연령")["인구"].reindex(age_idx, fill_value=0).values
    fig, ax = plt.subplots(figsize=(9, 10))
    ax.barh(age_idx, -m, label="남", color="#5B8FF9")
    ax.barh(age_idx, f, label="여", color="#F08BB4")
    ax.set_title(f"{region} 인구 피라미드")
    ax.set_xlabel("인구수")
    ax.set_ylabel("연령")
    ax.legend(loc="lower right")
    vmax = max(max(m), max(f)) if len(m) and len(f) else 0
    ax.set_xlim(-vmax * 1.1, vmax * 1.1)
    ax.invert_yaxis()
    return fig


def age_line(fig_df: pd.DataFrame, region: str, a_min: int, a_max: int):
    data = fig_df[(fig_df["지역"] == region) & (fig_df["연령"].between(a_min, a_max))]
    agg = data.groupby("연령", as_index=False)["인구"].sum()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(agg["연령"], agg["인구"], color="#4E89AE")
    ax.fill_between(agg["연령"], agg["인구"], color="#A8D0E6", alpha=0.5)
    ax.set_title(f"{region} 연령 분포")
    ax.set_xlabel("연령")
    ax.set_ylabel("인구수")
    return fig


def region_totals(fig_df: pd.DataFrame, regions, a_min: int, a_max: int):
    data = fig_df[fig_df["연령"].between(a_min, a_max)]
    agg = data.groupby("지역", as_index=False)["인구"].sum()
    if regions:
        agg = agg[agg["지역"].isin(regions)]
    agg = agg.sort_values("인구", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(agg["지역"], agg["인구"], color="#7FB77E")
    ax.set_title("지역별 총 인구 (선택 연령대)")
    ax.set_xlabel("지역")
    ax.set_ylabel("인구수")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    return fig


def to_cp949_bytes(df):
    buf = io.StringIO()
    df.to_csv(buf, index=False, encoding="cp949")
    return buf.getvalue().encode("cp949")


def main():
    set_korean_font()
    st.title("연령별 인구 현황 시각화 (Streamlit)")
    st.caption("CP-949 인코딩, pyplot 기반")

    default_gender = "202508_202508_연령별인구현황_월간_남녀구분.csv"
    default_total = "202508_202508_연령별인구현황_월간_남녀합계.csv"

    with st.sidebar:
        st.header("데이터")
        up_gender = st.file_uploader("남녀구분 CSV (cp-949)", type=["csv"], key="gender")
        up_total = st.file_uploader("남녀합계 CSV (cp-949)", type=["csv"], key="total")

    df_g_raw = pd.read_csv(up_gender, encoding="cp949", dtype=str, engine="python", errors="ignore") if up_gender else read_cp949(default_gender)
    df_t_raw = pd.read_csv(up_total, encoding="cp949", dtype=str, engine="python", errors="ignore") if up_total else read_cp949(default_total)

    df_g = tidy_gender(df_g_raw) if not df_g_raw.empty else pd.DataFrame()
    df_t = tidy_total(df_t_raw) if not df_t_raw.empty else pd.DataFrame()
    base = df_g if not df_g.empty else df_t

    if base.empty:
        st.warning("CSV가 비어있거나 찾을 수 없습니다. 파일을 업로드해 주세요.")
        return

    min_age = int(base["연령"].min())
    max_age = int(base["연령"].max())
    regions = sorted(base["지역"].dropna().unique().tolist())

    with st.sidebar:
        st.header("필터")
        selected = st.multiselect("지역 선택", regions, default=regions[:1])
        a_min, a_max = st.slider("연령 범위", min_value=min_age, max_value=max_age, value=(min_age, max_age))
        st.markdown("---")
        show_line = st.checkbox("연령 분포 라인", value=True)
        show_total = st.checkbox("지역별 총 인구", value=True)

    # KPI
    f = base.copy()
    if selected:
        f = f[f["지역"].isin(selected)]
    f = f[f["연령"].between(a_min, a_max)]
    c1, c2, c3 = st.columns(3)
    c1.metric("선택 인구 합", f"{int(f['인구'].sum()):,}" if not f.empty else "0")
    c2.metric("선택 지역 수", f"{len(set(f['지역']))}" if not f.empty else "0")
    c3.metric("연령 범위", f"{a_min}~{a_max}세")

    st.markdown("---")

    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("인구 피라미드")
        region = selected[0] if selected else regions[0]
        fig = pyramid(df_g if not df_g.empty else base, region, a_min, a_max)
        st.pyplot(fig, clear_figure=True, use_container_width=True)
        if len(selected) > 1:
            st.caption("피라미드는 첫 번째 선택 지역으로 표시됩니다.")

    with right:
        st.subheader("데이터 미리보기")
        st.dataframe(f.head(200), use_container_width=True, height=420)
        st.download_button("필터 결과 CSV (cp-949)", data=to_cp949_bytes(f), file_name="filtered_population_cp949.csv", mime="text/csv")

    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        if show_line:
            st.pyplot(age_line(base, region, a_min, a_max), clear_figure=True, use_container_width=True)
    with col2:
        if show_total:
            st.pyplot(region_totals(base, selected, a_min, a_max), clear_figure=True, use_container_width=True)


if __name__ == "__main__":
    main()


