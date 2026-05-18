"""
🚀 Space Data Center Logistics & Cost Simulator
================================================
우주 데이터센터 물류 및 비용 최적화 시뮬레이터 (MVP)
2026년 5월 기준

투자/협력사 데모용 프로토타입.
Streamlit Community Cloud 배포 최적화 버전.
"""

import streamlit as st
import pandas as pd
import numpy as np

# ───────────────────────────────────────────────────────────
# 페이지 기본 설정
# ───────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Space Logistics & Cost Simulator",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 우주/항공 느낌의 다크 테마
st.markdown(
    """
    <style>
    .stApp { background-color: #0b0f1a; }
    section[data-testid="stSidebar"] { background-color: #0e1626; }
    h1, h2, h3, h4 { color: #E6EDF7 !important; letter-spacing: 0.3px; }
    p, label, .stMarkdown { color: #C5D0E6; }
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #131c2e 0%, #182640 100%);
        padding: 14px 18px; border-radius: 12px;
        border: 1px solid #233452;
    }
    [data-testid="stMetricLabel"] { color: #8FA2C7 !important; font-weight: 600; }
    [data-testid="stMetricValue"] { color: #E6EDF7 !important; }
    [data-testid="stMetricDelta"] { color: #5BD0A1 !important; }
    .block-container { padding-top: 1.5rem; padding-bottom: 3rem; }
    hr { border-color: #233452 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ───────────────────────────────────────────────────────────
# 고정 설정값 (2026년 기준)
# ───────────────────────────────────────────────────────────
ORBITS = {
    "저궤도 (LEO)":   {"price_per_kg": 1500,  "desc": "고도 약 400km — Starlink/ISS 영역"},
    "달 궤도 (Moon)": {"price_per_kg": 15000, "desc": "고도 약 384,400km — Artemis 영역"},
}

MATERIALS = {
    "AI 서버 랙 (H100급)":     {"weight": 500, "attrition": 0.15, "power": 10.2,  "cost": 250000},
    "태양광 패널 모듈":         {"weight": 300, "attrition": 0.05, "power": -25.0, "cost": 15000},
    "특수 방열판 (Radiator)":  {"weight": 400, "attrition": 0.08, "power": 0.5,   "cost": 40000},
}

GROUND_DC = {"elec": 0.12, "pue": 1.55, "land": 18000}

SCENARIOS = {
    "직접 설정": None,
    "상업용 LEO 미션 (소규모 검증)": {
        "orbit": "저궤도 (LEO)", "rack": 10, "solar": 25, "radiator": 8, "discount": 50,
        "note": "스타트업/연구기관 PoC. H100 10랙 규모의 추론 워크로드 검증."
    },
    "메가스케일 AI 클러스터 (LEO)": {
        "orbit": "저궤도 (LEO)", "rack": 80, "solar": 180, "radiator": 60, "discount": 70,
        "note": "Hyperscaler급 LEO 클러스터. Starship 대량 발사 가정."
    },
    "달 전초기지 데이터센터": {
        "orbit": "달 궤도 (Moon)", "rack": 20, "solar": 80, "radiator": 25, "discount": 30,
        "note": "Artemis 협력 시나리오. 발사 단가 10배라 자재 최소화 + 발전량 여유 확보."
    },
}

# ───────────────────────────────────────────────────────────
# 헤더
# ───────────────────────────────────────────────────────────
st.title("🚀 우주 데이터센터 물류 및 비용 최적화 시뮬레이터")
st.caption(
    "AI 시대 지상 데이터센터의 전력·냉각 한계를 넘어, **궤도상 컴퓨팅 인프라**의 "
    "발사 비용·자재 수요·에너지 수지를 한눈에 시뮬레이션합니다. │ 2026년 기준 단가 적용"
)
st.divider()

# ───────────────────────────────────────────────────────────
# 사이드바
# ───────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ 미션 파라미터")

    st.subheader("📋 시나리오 프리셋")
    scenario = st.selectbox(
        "전문가 추천 시나리오 또는 직접 설정",
        list(SCENARIOS.keys()),
        help="우주물류 비즈니스 관점에서 자주 검토되는 3가지 시나리오를 프리셋으로 제공합니다."
    )
    preset = SCENARIOS[scenario]
    if preset:
        st.info("💡 " + preset["note"])
        d_orbit = preset["orbit"]
        d_rack = preset["rack"]
        d_solar = preset["solar"]
        d_rad = preset["radiator"]
        d_disc = preset["discount"]
    else:
        d_orbit = "저궤도 (LEO)"
        d_rack = 20
        d_solar = 20
        d_rad = 20
        d_disc = 40

    st.divider()
    st.subheader("🛰️ 목표 궤도")
    orbit_keys = list(ORBITS.keys())
    orbit_choice = st.selectbox("배치 궤도", orbit_keys, index=orbit_keys.index(d_orbit))
    orbit_info = ORBITS[orbit_choice]
    st.info(f"**{orbit_info['desc']}**\n\n발사 단가: **${orbit_info['price_per_kg']:,} / kg**")

    st.divider()
    st.subheader("📦 자재 도입 수량")
    defaults = {
        "AI 서버 랙 (H100급)": d_rack,
        "태양광 패널 모듈": d_solar,
        "특수 방열판 (Radiator)": d_rad,
    }
    quantities = {}
    for name, spec in MATERIALS.items():
        quantities[name] = st.slider(
            name, 0, 200, defaults[name], 1,
            help=f"단위 {spec['weight']}kg / 연 마모율 {int(spec['attrition']*100)}%"
        )

    st.divider()
    st.subheader("🚀 발사 비용 최적화")
    discount = st.slider(
        "Starship 재사용 할인율 (%)", 0, 90, d_disc, 5,
        help="SpaceX Starship 완전 재사용 정착 시 단가 절감. 2026 검증 단계는 30~50%가 현실적."
    )

# ───────────────────────────────────────────────────────────
# 계산
# ───────────────────────────────────────────────────────────
base_price = orbit_info["price_per_kg"]
opt_price = base_price * (1 - discount / 100.0)

total_kg = 0.0
total_mat_cost = 0.0
rows = []
for name, spec in MATERIALS.items():
    qty = quantities[name]
    w = qty * spec["weight"]
    c = qty * spec["cost"]
    p = qty * spec["power"]
    total_kg += w
    total_mat_cost += c
    rows.append({
        "자재": name, "수량": qty,
        "총 무게(kg)": w, "자재비(USD)": c, "전력(kW)": round(p, 1),
    })

launch_base = total_kg * base_price
launch_opt = total_kg * opt_price
savings = launch_base - launch_opt
mission_total = total_mat_cost + launch_opt

# ───────────────────────────────────────────────────────────
# 핵심 KPI
# ───────────────────────────────────────────────────────────
st.subheader("📊 미션 핵심 지표")
c1, c2, c3, c4 = st.columns(4)
c1.metric("총 페이로드 무게", f"{total_kg:,.0f} kg", f"{total_kg/1000:.2f} 톤")
c2.metric("기본 발사 비용", f"${launch_base/1e6:,.2f}M")
c3.metric(
    "🚀 최적화 발사 비용",
    f"${launch_opt/1e6:,.2f}M",
    f"-${savings/1e6:,.2f}M ({discount}% 절감)",
    delta_color="inverse",
)
c4.metric("총 미션 비용", f"${mission_total/1e6:,.2f}M")

st.divider()

# ───────────────────────────────────────────────────────────
# 자재 구성
# ───────────────────────────────────────────────────────────
st.subheader("🧾 자재 구성 상세 (Bill of Materials)")
df_mat = pd.DataFrame(rows)
st.dataframe(df_mat, use_container_width=True, hide_index=True)

# ───────────────────────────────────────────────────────────
# 12개월 예측
# ───────────────────────────────────────────────────────────
st.subheader("📈 향후 12개월 누적 예비 자재 수요 예측")
st.caption("각 자재의 연간 마모율을 월 단위로 분해하여 누적 수요를 산정 (월 마모율 ≈ 연간 ÷ 12)")

months = np.arange(1, 13)
fdata = {}
for name, spec in MATERIALS.items():
    init_mass = quantities[name] * spec["weight"]
    mrate = spec["attrition"] / 12.0
    fdata[name] = np.round(init_mass * mrate * months, 1)

df_f = pd.DataFrame(fdata, index=[f"M{m:02d}" for m in months])
df_f["합계(kg)"] = df_f.sum(axis=1)

ca, cb = st.columns([1, 1.3])
with ca:
    st.markdown("**📋 월별 누적 예비 수요 (kg)**")
    st.dataframe(df_f, use_container_width=True)
with cb:
    st.markdown("**📉 누적 수요 추이**")
    df_chart = df_f.drop(columns=["합계(kg)"])
    st.line_chart(df_chart, height=380)

resupply_kg = float(df_f["합계(kg)"].iloc[-1])
resupply_cost = resupply_kg * opt_price
st.info(
    f"🔮 **12개월 시점 누적 예비 자재: {resupply_kg:,.1f} kg** → "
    f"재보급 발사 추가 비용 ≈ **${resupply_cost/1e6:,.2f}M**"
)
st.divider()

# ───────────────────────────────────────────────────────────
# 에너지 수지
# ───────────────────────────────────────────────────────────
st.subheader("⚡ 에너지 수지 분석 (Power Balance)")
consume = sum(quantities[n] * MATERIALS[n]["power"]
              for n in MATERIALS if MATERIALS[n]["power"] > 0)
generate = -sum(quantities[n] * MATERIALS[n]["power"]
                for n in MATERIALS if MATERIALS[n]["power"] < 0)
net = consume - generate

e1, e2, e3 = st.columns(3)
e1.metric("⚡ 총 전력 소비", f"{consume:,.1f} kW")
e2.metric("☀️ 태양광 발전량", f"{generate:,.1f} kW")
if net <= 0:
    e3.metric("🟢 에너지 수지", f"+{abs(net):,.1f} kW 여유", "자급자족 가능")
    st.success(f"✅ **에너지 자립 가능**: 발전이 소비를 {abs(net):,.1f} kW 초과합니다.")
else:
    e3.metric("🔴 에너지 수지", f"-{net:,.1f} kW 부족", "발전 보강 필요", delta_color="inverse")
    need = int(np.ceil(net / 25))
    st.error(f"⚠️ **전력 부족**: {net:,.1f} kW 추가 필요. 태양광 패널 약 **{need}개** 추가 권장.")

st.divider()

# ───────────────────────────────────────────────────────────
# 지상 DC 비교
# ───────────────────────────────────────────────────────────
st.subheader("🌍 지상 데이터센터 대비 비교 분석")
rack_cnt = quantities["AI 서버 랙 (H100급)"]
rack_power = MATERIALS["AI 서버 랙 (H100급)"]["power"]
g_elec = rack_cnt * rack_power * 24 * 365 * GROUND_DC["pue"] * GROUND_DC["elec"]
g_land = rack_cnt * GROUND_DC["land"]
g_opex = g_elec + g_land
s_opex = resupply_cost

g1, g2, g3 = st.columns(3)
g1.metric("🏢 지상 DC 연간 운영비", f"${g_opex/1e6:,.2f}M/년")
g2.metric("🛰️ 우주 DC 연간 재보급비", f"${s_opex/1e6:,.2f}M/년")

diff = g_opex - s_opex
if diff > 0:
    pct = diff / max(g_opex, 1) * 100
    g3.metric("💰 연간 절감액", f"${diff/1e6:,.2f}M", f"{pct:.1f}% 절감")
else:
    pct = abs(diff) / max(g_opex, 1) * 100
    g3.metric("📈 추가 비용", f"${abs(diff)/1e6:,.2f}M", f"+{pct:.1f}%", delta_color="inverse")

if diff > 0 and rack_cnt > 0:
    payback = mission_total / diff
    st.success(
        f"📊 **투자 회수 기간 (Payback): 약 {payback:.1f}년** │ "
        f"초기 투자 ${mission_total/1e6:,.2f}M ÷ 연간 절감 ${diff/1e6:,.2f}M"
    )
elif rack_cnt == 0:
    st.warning("⚠️ AI 서버 랙을 1개 이상 배치하면 ROI 분석이 활성화됩니다.")
else:
    st.warning("현재 구성으로는 비용 우위가 없습니다. 할인율을 높이거나 페이로드를 조정하세요.")

st.divider()
st.caption(
    "📌 MVP 프로토타입. 단가(2026): LEO $1,500/kg, Moon $15,000/kg, "
    "미 산업용 전기료 $0.12/kWh, 평균 PUE 1.55. "
    "실제 설계 시 보험·지상국·궤도 유지·통신 비용 추가 반영 필요."
)
