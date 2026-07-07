import pandas as pd
import streamlit as st
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

st.set_page_config(page_title="제주도 카페 지도", layout="wide")

CSV_PATH = "제주상권.csv"


@st.cache_data
def load_cafes():
    df = pd.read_csv(CSV_PATH, encoding="cp949")
    df = df[df["상권업종소분류명"] == "카페"].copy()
    df = df.dropna(subset=["경도", "위도"])
    cols = [
        "상호명", "상권업종중분류명", "상권업종소분류명",
        "시군구명", "행정동명", "도로명주소", "지번주소",
        "경도", "위도",
    ]
    df = df[cols].rename(columns={"경도": "lon", "위도": "lat"})
    return df.reset_index(drop=True)


cafes = load_cafes()

st.title("☕ 제주도 카페 지도")

# ---------------- 왼쪽 사이드바: 검색 탭 ----------------
with st.sidebar:
    st.header("🔍 카페 검색")

    keyword = st.text_input("카페 이름 검색", placeholder="예: 스타벅스, 협재...")

    gu_options = ["전체"] + sorted(cafes["시군구명"].dropna().unique().tolist())
    gu = st.selectbox("시군구", gu_options)

    dong_pool = cafes[cafes["시군구명"] == gu] if gu != "전체" else cafes
    dong_options = ["전체"] + sorted(dong_pool["행정동명"].dropna().unique().tolist())
    dong = st.selectbox("행정동", dong_options)

    st.caption(f"전체 카페 수: {len(cafes):,}개")

filtered = cafes.copy()
if keyword:
    filtered = filtered[filtered["상호명"].str.contains(keyword, case=False, na=False)]
if gu != "전체":
    filtered = filtered[filtered["시군구명"] == gu]
if dong != "전체":
    filtered = filtered[filtered["행정동명"] == dong]

with st.sidebar:
    st.divider()
    st.subheader("검색 결과")
    st.write(f"{len(filtered):,}개 카페")
    st.dataframe(
        filtered[["상호명", "시군구명", "행정동명", "도로명주소"]],
        use_container_width=True,
        height=350,
    )

# ---------------- 지도 ----------------
st.subheader(f"지도 ({len(filtered):,}개 표시)")

if len(filtered) == 0:
    st.warning("검색 결과가 없습니다.")
else:
    if len(filtered) == 1:
        center = [filtered.iloc[0]["lat"], filtered.iloc[0]["lon"]]
        zoom = 15
    else:
        center = [filtered["lat"].mean(), filtered["lon"].mean()]
        zoom = 11

    m = folium.Map(location=center, zoom_start=zoom, tiles="OpenStreetMap")
    marker_cluster = MarkerCluster().add_to(m)

    MAX_MARKERS = 3000
    display_df = filtered.head(MAX_MARKERS)
    for _, row in display_df.iterrows():
        address = row["도로명주소"] if pd.notna(row["도로명주소"]) else row["지번주소"]
        popup_html = f"<b>{row['상호명']}</b><br>{address}"
        folium.Marker(
            location=[row["lat"], row["lon"]],
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=row["상호명"],
            icon=folium.Icon(color="darkgreen", icon="info-sign"),
        ).add_to(marker_cluster)

    if len(filtered) > MAX_MARKERS:
        st.caption(f"※ 검색 결과가 많아 상위 {MAX_MARKERS:,}개만 지도에 표시합니다.")

    st_folium(m, use_container_width=True, height=550, returned_objects=[])

st.divider()

# ---------------- 데이터 분석 자료 ----------------
st.header("📊 데이터 분석")

col1, col2, col3 = st.columns(3)
col1.metric("전체 카페 수", f"{len(cafes):,}")
col2.metric("검색 결과 수", f"{len(filtered):,}")
top_dong = filtered["행정동명"].value_counts().idxmax() if len(filtered) else "-"
col3.metric("카페가 가장 많은 동", top_dong)

tab1, tab2, tab3 = st.tabs(["시군구별 분포", "행정동 TOP 10", "원본 데이터"])

with tab1:
    if len(filtered):
        st.bar_chart(filtered["시군구명"].value_counts())
    else:
        st.info("검색 결과가 없습니다.")

with tab2:
    if len(filtered):
        dong_counts = filtered["행정동명"].value_counts().head(10)
        st.bar_chart(dong_counts)
        st.dataframe(dong_counts.rename("카페 수"), use_container_width=True)
    else:
        st.info("검색 결과가 없습니다.")

with tab3:
    st.dataframe(filtered, use_container_width=True)
