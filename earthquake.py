import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import numpy as np

# 페이지 설정
st.set_page_config(
    page_title="실시간 지진 데이터 모니터링",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 데이터 불러오기 (원본 로직 완벽 유지 + 캐싱 적용으로 속도 향상)
@st.cache_data
def load_data():
    try:
        df = pd.read_csv("earthquake.csv")
        return df
    except FileNotFoundError:
        st.error("데이터 파일('earthquake.csv')을 찾을 수 없습니다.")
        st.stop()

df_new = load_data()

# 위험도 사전
risk_dict = {0: '높음', 1: '낮음', 2: '중간'}

# 군집 색상 (네온 테마로 변경)
colors = {0: '#FF3D00', 1: '#00E5FF', 2: '#FFEA00'}  # 0: 주황/빨강, 1: 네온 블루, 2: 옐로우

# [UI 변경] 첨단 관제 센터 느낌의 다크 네이비 테마 적용
st.markdown("""
<style>
/* 전체 화면 배경 및 글꼴 */
.stApp {
    background-color: #0B0F19 !important;
}
body {
    background-color: #0B0F19;
    font-family: 'Noto Sans KR', 'Segoe UI', Tahoma, sans-serif;
}
/* 슬라이더 디자인 (네온 블루 테마) */
.stSlider {
    padding-top: 5px;
    padding-bottom: 10px;
}
.stSlider [role="slider"] {
    background-color: #00E5FF !important;
    border: 2px solid white !important;
    box-shadow: 0 0 10px rgba(0, 229, 255, 0.8);
}
.stSlider label {
    color: #A0ABC0 !important;
    font-weight: 600;
}
h1, h2, h3, p, span, label {
    color: #E2E8F0 !important;
}

/* 사이드바 스타일 (관제실 패널 느낌) */
[data-testid="stSidebar"] {
    background-color: #111827 !important;
    border-right: 1px solid #1F2937;
}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #00E5FF !important;
}
[data-testid="stSidebar"] .stButton>button {
    background: linear-gradient(135deg, #0072FF, #00C6FF) !important;
    color: white !important;
    border-radius: 6px;
    border: none;
    padding: 10px 20px;
    font-weight: bold;
    letter-spacing: 1.5px;
    width: 100%;
    box-shadow: 0 0 12px rgba(0, 198, 255, 0.4);
    transition: 0.3s;
}
[data-testid="stSidebar"] .stButton>button:hover {
    background: linear-gradient(135deg, #005BEA, #00C6FF) !important;
    box-shadow: 0 0 18px rgba(0, 198, 255, 0.7);
    transform: scale(1.02);
}

/* 메인 화면 스타일 */
.stTitle {
    color: #00E5FF !important;
    font-weight: 800;
    text-shadow: 0 0 10px rgba(0,229,255,0.3);
}

/* 결과 출력 얼럿 세련되게 변경 */
.stAlert {
    background-color: #1F2937 !important;
    border-left: 4px solid #00E5FF !important;
    border-radius: 4px;
    color: #E2E8F0 !important;
}
</style>
""", unsafe_allow_html=True)

# 사이드바 구성 (원본 기능 유지)
st.sidebar.title("📡 지진 조기 경보 패널")
st.sidebar.markdown("---")
st.sidebar.subheader("관측 진앙지 좌표")

lat = st.sidebar.slider(
    "🌐 위도 (Latitude)",
    min_value=1.0,
    max_value=90.0,
    value=37.5,
    step=0.1
)

lon = st.sidebar.slider(
    "🌍 경도 (Longitude)",
    min_value=1.0,
    max_value=180.0,
    value=127.0,
    step=0.1
)

# 사이드바 정보 패널 디자인 변경 (글래스모피즘 스타일)
st.sidebar.markdown(
    f"""
    <div style="
        background: rgba(31, 41, 55, 0.7);
        backdrop-filter: blur(10px);
        padding: 15px;
        border-radius: 10px;
        border: 1px solid rgba(0, 229, 255, 0.2);
        margin-top: 15px;
        color: #E2E8F0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);">
        <b style='color:#00E5FF;'>📍 타겟 좌표</b><br>
        <span style='font-size:1.1em;'>LAT : {lat:.2f}</span><br>
        <span style='font-size:1.1em;'>LON : {lon:.2f}</span>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.markdown("---")
analysis_button = st.sidebar.button("위험도 정밀 분석")

# 메인 화면
st.title("🌐 글로벌 지진파 분석 시스템")
st.markdown("---")
st.write("선택하신 좌표를 중심으로 과거 지진 발생 데이터를 탐색하여, 해당 지역의 상대적 지진 위험도를 도출합니다. (※ 본 시스템은 분석용 참고 자료입니다.)")

# 버튼 클릭 시 (원본 제어 흐름 완벽 유지)
if analysis_button:

    # 주변 지진 찾기 (원본 범위 계산 로직 유지)
    near_df = df_new[
        (df_new['위도'] >= lat - 5) &
        (df_new['위도'] <= lat + 5) &
        (df_new['경도'] >= lon - 5) &
        (df_new['경도'] <= lon + 5)
    ]

    # 주변 데이터가 없는 경우
    if len(near_df) == 0:
        st.sidebar.warning("해당 위치 주변에 충분한 지진 데이터가 없습니다. 분석 범위를 넓혀보세요.")

    else:
        # 군집 비율 계산
        cluster_ratio = near_df['cluster'].value_counts(normalize=True)

        # 가장 많은 군집
        main_cluster = cluster_ratio.idxmax()

        # 위험도 출력
        danger_level = risk_dict[main_cluster]
        if danger_level == '높음':
            st.error(f"🔴 **[경보] 분석 결과: 위험도 높음** — 해당 지역은 강진 발생 이력이 빈번합니다. 주의가 필요합니다.")
        elif danger_level == '중간':
            st.warning(f"🟡 **[주의] 분석 결과: 위험도 중간** — 해당 지역은 중소 규모의 진동 발생 가능성이 있습니다.")
        else:
            st.success(f"🟢 **[안전] 분석 결과: 위험도 낮음** — 해당 지역은 구조적으로 비교적 안정적인 상태입니다.")

        # [UI 변경] 지도 생성: CartoDB Dark Matter 기반의 데이터 시각화 맵
        m = folium.Map(
            location=[lat, lon], 
            zoom_start=6,
            tiles="CartoDB dark_matter"
        )

        # -----------------------------------------------------------------
        # [UI 신규 연출] 레이더 스윕(Radar Sweep) 느낌의 동심원 이펙트
        # -----------------------------------------------------------------
        wave_radii = [30, 80, 150, 250] # 퍼지는 범위 조정
        wave_opacities = [0.6, 0.3, 0.15, 0.05]
        wave_colors = ["#00E5FF", "#00E5FF", "#00C6FF", "#0072FF"] # 네온 블루 톤
        
        for r, op, c in zip(wave_radii, wave_opacities, wave_colors):
            folium.Circle(
                location=[lat, lon],
                radius=r * 1000, 
                color=c,
                weight=1.5,
                fill=True,
                fill_color=c,
                fill_opacity=op,
                dash_array="4, 8"
            ).add_to(m)
        # -----------------------------------------------------------------

        # 데이터 샘플링 (원본 로직 유지)
        df_sample = df_new.sample(min(500, len(df_new)), random_state=42)

        # 지도에 과거 지진 점 표시 (원본 로직 유지 + 시인성 강화)
        for i in range(len(df_sample)):
            cluster = df_sample.iloc[i]['cluster']
            scale = df_sample.iloc[i]['규모']

            folium.CircleMarker(
                location=[
                    df_sample.iloc[i]['위도'],
                    df_sample.iloc[i]['경도']
                ],
                radius=scale * 1.8, # 데이터 크기 시각화 보정 (조금 더 크게)
                color='#1F2937',    # 테두리를 어둡게 하여 야간 맵에서 빛나는 효과 연출
                weight=1,
                fill=True,
                fill_color=colors[cluster],
                fill_opacity=0.85
            ).add_to(m)

        # 사용자 위치 표시 (레이더 마커 느낌)
        folium.Marker(
            location=[lat, lon],
            popup="📍 분석 기준점",
            icon=folium.Icon(color='lightgray', icon='crosshairs', prefix='fa') 
        ).add_to(m)

        # 스트림릿에 지도 출력 (원본 규격 유지)
        st_folium(m, use_container_width=True, height=600, returned_objects=[])

# 푸터 (컨셉에 맞추어 디자인 고도화)
st.markdown("---")
st.markdown("<p style='text-align: center; color: #4B5563; font-size: 0.85rem;'>EARTHQUAKE MONITORING & ANALYSIS SYSTEM | © 2026 Geo-Data Analytics Team.</p>", unsafe_allow_html=True)