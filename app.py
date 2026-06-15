import streamlit as st
import pandas as pd
import datetime
import altair as alt

# ──────────────────────────────────────────────
# 1. 페이지 기본 설정 및 메타데이터
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="스마트 가계부 (Smart Budget Tracker)",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ──────────────────────────────────────────────
# 2. 커스텀 CSS 스타일링 (Premium Glassmorphism & 버튼 색상)
# ──────────────────────────────────────────────
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700&display=swap');
        
        /* 전체 폰트 설정 */
        html, body, [data-testid="stAppViewContainer"] {
            font-family: 'Noto Sans KR', sans-serif;
        }
        
        /* 메트릭 카드 프리미엄 카드 디자인 */
        div[data-testid="metric-container"] {
            background-color: rgba(120, 120, 120, 0.06);
            border: 1px solid rgba(120, 120, 120, 0.15);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.02);
            backdrop-filter: blur(10px);
            transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        }
        div[data-testid="metric-container"]:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 15px rgba(0, 0, 0, 0.05);
            border-color: rgba(120, 120, 120, 0.25);
        }
        
        /* 프로그레스바 스타일 미세조정 */
        .stProgress > div > div > div > div {
            background-image: linear-gradient(to right, #4CAF50, #81C784);
        }

        /* 🟢 '수정' 버튼 스타일 (초록색) */
        div[data-testid="element-container"]:has(div.edit-btn-wrapper) + div[data-testid="element-container"] button {
            background-color: #2ECC71 !important;
            color: white !important;
            border-color: #2ECC71 !important;
        }
        div[data-testid="element-container"]:has(div.edit-btn-wrapper) + div[data-testid="element-container"] button:hover {
            background-color: #27AE60 !important;
            border-color: #27AE60 !important;
        }
        
        /* 🔴 '삭제' 버튼 스타일 (빨간색) */
        div[data-testid="element-container"]:has(div.delete-btn-wrapper) + div[data-testid="element-container"] button {
            background-color: #E74C3C !important;
            color: white !important;
            border-color: #E74C3C !important;
        }
        div[data-testid="element-container"]:has(div.delete-btn-wrapper) + div[data-testid="element-container"] button:hover {
            background-color: #C0392B !important;
            border-color: #C0392B !important;
        }
    </style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# 3. 데이터 저장 공간 및 샘플 데이터 초기화 (session_state)
# ──────────────────────────────────────────────
if "transactions" not in st.session_state:
    st.session_state.transactions = [
        {"날짜": "2026-06-01", "구분": "수입", "카테고리": "월급", "금액": 3200000, "내역": "6월 기본 급여"},
        {"날짜": "2026-06-03", "구분": "지출", "카테고리": "식비", "금액": 15000, "내역": "점심 식사 (김치찌개)"},
        {"날짜": "2026-06-05", "구분": "지출", "카테고리": "교통비", "금액": 55000, "내역": "교통카드 충전"},
        {"날짜": "2026-06-08", "구분": "지출", "카테고리": "쇼핑", "금액": 89000, "내역": "여름 반팔 셔츠"},
        {"날짜": "2026-06-10", "구분": "지출", "카테고리": "주거/통신", "금액": 120000, "내역": "통신 요금 납부"},
        {"날짜": "2026-06-12", "구분": "수입", "카테고리": "부업/기타", "금액": 80000, "내역": "중고물품 판매"},
        {"날짜": "2026-06-14", "구분": "지출", "카테고리": "식비", "금액": 42000, "내역": "저녁 외식"},
        {"날짜": "2026-06-15", "구분": "지출", "카테고리": "문화/생활", "금액": 24000, "내역": "영화 관람 및 팝콘"},
    ]

if "budget" not in st.session_state:
    st.session_state.budget = 1000000  # 기본 목표 지출 예산: 1,000,000 원

# 카테고리 정의
INCOME_CATEGORIES = ["월급", "부업/기타", "용돈", "금융소득"]
EXPENSE_CATEGORIES = ["식비", "교통비", "쇼핑", "주거/통신", "문화/생활", "의료/건강", "기타 지출"]


# ──────────────────────────────────────────────
# 3.5. 수정 및 삭제 모달 다이얼로그 (@st.dialog)
# ──────────────────────────────────────────────
@st.dialog("📋 거래 내역 수정", width="small")
def edit_transaction_dialog(index):
    transaction = st.session_state.transactions[index]
    st.markdown("선택한 내역의 상세 정보를 수정하고 저장하세요.")
    
    t_type = st.radio("구분", ["지출", "수입"], index=0 if transaction["구분"] == "지출" else 1, horizontal=True)
    
    categories = EXPENSE_CATEGORIES if t_type == "지출" else INCOME_CATEGORIES
    try:
        cat_idx = categories.index(transaction["카테고리"])
    except ValueError:
        cat_idx = 0
    t_category = st.selectbox("카테고리", categories, index=cat_idx)
    
    try:
        init_date = datetime.datetime.strptime(transaction["날짜"], "%Y-%m-%d").date()
    except Exception:
        init_date = datetime.date.today()
    t_date = st.date_input("날짜", init_date)
    
    t_amount = st.number_input("금액 (원)", min_value=0, value=int(transaction["금액"]), step=1000, format="%d")
    t_description = st.text_input("내역 요약 (메모)", value=transaction["내역"])
    
    st.write("")
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("💾 저장하기", type="primary", use_container_width=True):
            if t_amount <= 0:
                st.error("금액은 0원보다 커야 합니다.")
            elif not t_description.strip():
                st.error("내역 요약을 입력해 주세요.")
            else:
                st.session_state.transactions[index] = {
                    "날짜": t_date.strftime("%Y-%m-%d"),
                    "구분": t_type,
                    "카테고리": t_category,
                    "금액": int(t_amount),
                    "내역": t_description.strip()
                }
                st.success("수정되었습니다!")
                st.rerun()
    with col_btn2:
        if st.button("❌ 취소", use_container_width=True):
            st.rerun()


@st.dialog("⚠️ 거래 내역 삭제 확인", width="small")
def delete_transaction_dialog(index):
    transaction = st.session_state.transactions[index]
    st.warning("정말로 이 거래 내역을 삭제하시겠습니까?")
    st.markdown(f"""
    - **날짜**: {transaction['날짜']}
    - **구분**: {transaction['구분']}
    - **카테고리**: {transaction['카테고리']}
    - **금액**: **{transaction['금액']:,} 원**
    - **메모**: {transaction['내역']}
    """)
    
    st.write("")
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("🗑️ 예, 삭제합니다", type="primary", use_container_width=True):
            st.session_state.transactions.pop(index)
            st.success("삭제 완료되었습니다.")
            st.rerun()
    with col_btn2:
        if st.button("취소", use_container_width=True):
            st.rerun()


# ──────────────────────────────────────────────
# 4. 사이드바 - 지출 한도 설정 및 내역 등록
# ──────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ 설정 & 내역 입력")
    st.markdown("가계부 설정과 신규 내역 등록을 할 수 있습니다.")
    st.divider()
    
    # 4-1. 예산 설정
    st.subheader("📍 월간 지출 예산 설정")
    budget_input = st.number_input(
        "목표 예산 (원)",
        min_value=0,
        value=st.session_state.budget,
        step=50000,
        format="%d"
    )
    if budget_input != st.session_state.budget:
        st.session_state.budget = budget_input
        st.success("예산 설정이 업데이트되었습니다.")
        
    st.divider()
    
    # 4-2. 수입/지출 신규 내역 추가
    st.subheader("➕ 신규 내역 등록")
    t_type = st.radio("구분", ["지출", "수입"], horizontal=True)
    
    categories = EXPENSE_CATEGORIES if t_type == "지출" else INCOME_CATEGORIES
    t_category = st.selectbox("카테고리 선택", categories)
    
    t_date = st.date_input("날짜", datetime.date.today())
    t_amount = st.number_input("금액 (원)", min_value=0, step=1000, value=0, format="%d")
    t_description = st.text_input("내역 요약 (메모)", placeholder="예: 점심 식사, 급여 등")
    
    if st.button("내역 추가하기", type="primary", use_container_width=True):
        if t_amount <= 0:
            st.error("금액은 0원보다 커야 합니다.")
        elif not t_description.strip():
            st.error("내역 요약(메모)을 입력해 주세요.")
        else:
            new_transaction = {
                "날짜": t_date.strftime("%Y-%m-%d"),
                "구분": t_type,
                "카테고리": t_category,
                "금액": int(t_amount),
                "내역": t_description.strip()
            }
            st.session_state.transactions.append(new_transaction)
            st.success(f"'{t_description.strip()}' 추가 완료!")
            st.rerun()

# ──────────────────────────────────────────────
# 5. 메인 레이아웃 - 대시보드 및 지출 리포트
# ──────────────────────────────────────────────
st.title("💰 스마트 가계부 (Smart Budget Tracker)")
st.markdown("실시간 수입/지출 현황과 카테고리별 분석 차트를 통해 소비 패턴을 관리해 보세요.")
st.divider()

# 데이터 로딩 및 계산
if len(st.session_state.transactions) > 0:
    df = pd.DataFrame(st.session_state.transactions)
    df["날짜"] = pd.to_datetime(df["날짜"])
    df = df.sort_values(by="날짜", ascending=False)
    
    total_income = df[df["구분"] == "수입"]["금액"].sum()
    total_expense = df[df["구분"] == "지출"]["금액"].sum()
    balance = total_income - total_expense
    
    budget = st.session_state.budget
    budget_usage_pct = (total_expense / budget * 100) if budget > 0 else 0
else:
    df = pd.DataFrame(columns=["날짜", "구분", "카테고리", "금액", "내역"])
    total_income = 0
    total_expense = 0
    balance = 0
    budget = st.session_state.budget
    budget_usage_pct = 0

# 5-1. 상단 핵심 요약 지표 (Metrics)
col_m1, col_m2, col_m3 = st.columns(3)
with col_m1:
    st.metric(label="💵 총 수입", value=f"{total_income:,.0f} 원")
with col_m2:
    st.metric(label="💸 총 지출", value=f"{total_expense:,.0f} 원")
with col_m3:
    balance_color = "normal" if balance >= 0 else "inverse"
    st.metric(
        label="🏦 현재 잔액", 
        value=f"{balance:,.0f} 원", 
        delta=f"{balance:,.0f} 원" if balance != 0 else None, 
        delta_color=balance_color
    )

st.write("")  # 간격 띄우기

# 5-2. 지출 예산 진행도
st.subheader("🎯 이번 달 지출 예산 현황")
progress_val = min(budget_usage_pct / 100.0, 1.0)
st.progress(progress_val)

col_b1, col_b2 = st.columns([3, 1])
with col_b1:
    st.write(f"설정 예산 **{budget:,.0f}원** 중 **{total_expense:,.0f}원** 사용 중")
with col_b2:
    st.markdown(f"<p style='text-align: right; font-weight: bold; font-size: 1.1rem;'>예산 대비 지출: {budget_usage_pct:.1f}%</p>", unsafe_allow_html=True)

# 예산 사용률 경고 시스템
if budget_usage_pct >= 100:
    st.error("🚨 경고: 예산을 초과하여 소비하셨습니다! 지출 관리가 시급합니다.")
elif budget_usage_pct >= 80:
    st.warning("⚠️ 주의: 예산의 80% 이상을 소비하셨습니다. 불필요한 소비를 줄이세요.")
else:
    st.info("✅ 안전: 예산 범위 내에서 안정적인 소비 흐름을 유지하고 있습니다.")

st.divider()

# 5-3. 소비 패턴 시각화 대시보드
st.subheader("📊 지출 분석 차트")
chart_col1, chart_col2 = st.columns(2)

expense_df = df[df["구분"] == "지출"]

# 왼쪽: 카테고리별 지출 비율 (도넛 차트)
with chart_col1:
    if not expense_df.empty:
        category_summary = expense_df.groupby("카테고리")["금액"].sum().reset_index()
        
        donut_chart = alt.Chart(category_summary).mark_arc(innerRadius=60, stroke="#fff").encode(
            theta=alt.Theta(field="금액", type="quantitative"),
            color=alt.Color(
                field="카테고리", 
                type="nominal", 
                scale=alt.Scale(scheme="tableau10"),
                legend=alt.Legend(title="지출 카테고리")
            ),
            tooltip=[
                alt.Tooltip("카테고리:N", title="분류"), 
                alt.Tooltip("금액:Q", format=",d", title="누적 금액(원)")
            ]
        ).properties(
            title="카테고리별 지출 점유율 (도넛 차트)",
            height=320
        ).configure_title(
            fontSize=14,
            anchor="start"
        )
        st.altair_chart(donut_chart, use_container_width=True)
    else:
        st.info("💡 등록된 지출 내역이 없습니다. 지출 내역을 추가해 보세요.")

# 오른쪽: 수입 vs 지출 일별 추이 (라인/영역 차트)
with chart_col2:
    if not df.empty:
        # 날짜와 구분별 금액 합계
        trend_df = df.groupby(["날짜", "구분"])["금액"].sum().unstack(fill_value=0).reset_index()
        
        # 수입과 지출 컬럼 보장
        if "수입" not in trend_df.columns:
            trend_df["수입"] = 0
        if "지출" not in trend_df.columns:
            trend_df["지출"] = 0
            
        trend_melted = trend_df.melt(id_vars=["날짜"], value_vars=["수입", "지출"], var_name="구분", value_name="금액")
        
        # 날짜 포맷 확인 후 Altair 그리기
        import altair as alt
        trend_chart = alt.Chart(trend_melted).mark_line(point=True, strokeWidth=3).encode(
            x=alt.X("날짜:T", title="날짜", axis=alt.Axis(format="%Y-%m-%d", labelAngle=-30)),
            y=alt.Y("금액:Q", title="금액 (원)"),
            color=alt.Color(
                "구분:N", 
                scale=alt.Scale(domain=["수입", "지출"], range=["#2ECC71", "#E74C3C"]),
                legend=alt.Legend(title="구분")
            ),
            tooltip=[
                alt.Tooltip("날짜:T", format="%Y-%m-%d", title="날짜"),
                alt.Tooltip("구분:N", title="유형"),
                alt.Tooltip("금액:Q", format=",d", title="금액(원)")
            ]
        ).properties(
            title="수입 vs 지출 일별 추이",
            height=320
        ).configure_title(
            fontSize=14,
            anchor="start"
        )
        st.altair_chart(trend_chart, use_container_width=True)
    else:
        st.info("💡 수입/지출 내역이 충분하지 않아 추이 그래프를 생성할 수 없습니다.")

st.divider()

# ──────────────────────────────────────────────
# 6. 전체 내역 조회 & 상세 필터링 (수정/삭제 액션 추가)
# ──────────────────────────────────────────────
st.subheader("📋 전체 거래 기록 조회")

# 필터 옵션
filter_col1, filter_col2, filter_col3 = st.columns(3)
with filter_col1:
    filter_type = st.selectbox("유형 필터", ["전체", "수입", "지출"])
with filter_col2:
    all_cats = ["전체"] + sorted(list(df["카테고리"].unique())) if not df.empty else ["전체"]
    filter_cat = st.selectbox("카테고리 필터", all_cats)
with filter_col3:
    search_query = st.text_input("메모(내역) 검색", placeholder="검색하고 싶은 키워드를 입력하세요...")

# 필터링 로직 적용
filtered_df = df.copy()
if filter_type != "전체":
    filtered_df = filtered_df[filtered_df["구분"] == filter_type]
if filter_cat != "전체":
    filtered_df = filtered_df[filtered_df["카테고리"] == filter_cat]
if search_query.strip():
    filtered_df = filtered_df[filtered_df["내역"].str.contains(search_query, case=False, na=False)]

# 개별 내역 리스트 출력
if not filtered_df.empty:
    # 테이블 헤더 스타일링 (flex-box 정렬)
    st.markdown("""
        <div style="background-color: rgba(120, 120, 120, 0.08); padding: 12px; border-radius: 8px; font-weight: bold; margin-bottom: 15px;">
            <div style="display: flex; flex-direction: row; align-items: center; text-align: center;">
                <div style="width: 15%;">날짜</div>
                <div style="width: 10%;">유형</div>
                <div style="width: 15%;">카테고리</div>
                <div style="width: 20%; text-align: right; padding-right: 15px;">금액</div>
                <div style="width: 25%; text-align: left; padding-left: 10px;">메모 (내역 요약)</div>
                <div style="width: 7.5%;">수정</div>
                <div style="width: 7.5%;">삭제</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # 각 행 데이터를 컬럼 배치 형태로 렌더링
    for idx, row in filtered_df.iterrows():
        col1, col2, col3, col4, col5, col6, col7 = st.columns([1.5, 1, 1.5, 2, 2.5, 0.75, 0.75])
        
        with col1:
            st.markdown(f"<p style='text-align: center; margin-top: 8px;'>{row['날짜'].strftime('%Y-%m-%d')}</p>", unsafe_allow_html=True)
        with col2:
            badge_color = "#2ECC71" if row["구분"] == "수입" else "#E74C3C"
            st.markdown(f"<p style='text-align: center; margin-top: 8px; color: {badge_color}; font-weight: bold;'>{row['구분']}</p>", unsafe_allow_html=True)
        with col3:
            st.markdown(f"<p style='text-align: center; margin-top: 8px;'>{row['카테고리']}</p>", unsafe_allow_html=True)
        with col4:
            st.markdown(f"<p style='text-align: right; margin-top: 8px; font-weight: 500; padding-right: 15px;'>{row['금액']:,.0f} 원</p>", unsafe_allow_html=True)
        with col5:
            st.markdown(f"<p style='text-align: left; margin-top: 8px; padding-left: 10px;'>{row['내역']}</p>", unsafe_allow_html=True)
        with col6:
            st.markdown('<div class="edit-btn-wrapper"></div>', unsafe_allow_html=True)
            if st.button("수정", key=f"edit_row_{idx}", use_container_width=True):
                edit_transaction_dialog(idx)
        with col7:
            st.markdown('<div class="delete-btn-wrapper"></div>', unsafe_allow_html=True)
            if st.button("삭제", key=f"del_row_{idx}", use_container_width=True):
                delete_transaction_dialog(idx)
else:
    st.info("검색 조건에 맞는 수입/지출 기록이 없습니다.")

st.divider()

# ──────────────────────────────────────────────
# 7. 데이터 백업 및 리셋 (CSV 다운로드 핫픽스 포함)
# ──────────────────────────────────────────────
manage_col1, manage_col2 = st.columns(2)

with manage_col1:
    st.subheader("💡 가계부 이용 가이드")
    st.info("""
    - **수정하기**: 내역 리스트 우측의 초록색 **수정** 버튼을 누르면 팝업 창이 표시되어 항목을 재설정할 수 있습니다.
    - **삭제하기**: 내역 리스트 우측의 빨간색 **삭제** 버튼을 누르면 한 번 더 확인한 후 데이터를 안전하게 삭제합니다.
    """)

with manage_col2:
    st.subheader("💾 데이터 관리 & 내보내기")
    
    if len(st.session_state.transactions) > 0:
        # CSV 내보내기 시 타입/인코딩 오류를 없애기 위해 세션에서 직접 데이터를 정제하여 생성
        csv_df = pd.DataFrame(st.session_state.transactions)
        csv_df = csv_df[["날짜", "구분", "카테고리", "금액", "내역"]]
        csv_df["날짜"] = csv_df["날짜"].astype(str)
        csv_data = csv_df.to_csv(index=False).encode("utf-8-sig")
        
        st.download_button(
            label="📥 CSV 파일로 전체 내역 다운로드",
            data=csv_data,
            file_name="가계부_거래내역.csv",
            mime="text/csv",
            use_container_width=True
        )
        
    if st.button("⚠️ 모든 데이터 초기화", type="primary", use_container_width=True):
        st.session_state.transactions = []
        st.success("모든 내역이 깨끗이 초기화되었습니다.")
        st.rerun()