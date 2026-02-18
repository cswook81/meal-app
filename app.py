import streamlit as st
import pandas as pd
import os
from datetime import datetime, timedelta
import barcode
from barcode.writer import ImageWriter
import base64
from io import BytesIO

# 파일 및 설정
MEAL_FILE = 'meal_data.csv'
USER_FILE = 'user_registry.csv'
ADMIN_PASSWORD = "1234"

# 1. 화면 기본 설정
st.set_page_config(page_title="간호사 식수 신청", layout="wide")

# [불짬뽕 전용 스타일 - 850px 전체 통합 정렬 유지]
st.markdown("""
    <style>
    .block-container {
        padding-top: 2rem;
        max-width: 850px !important;
        margin: 0 auto;
    }
    [data-testid="stSidebar"] .stVerticalBlock { display: flex; flex-direction: column; align-items: center; text-align: center; }
    [data-testid="stSidebar"] h3 { text-align: center !important; width: 100%; }
    [data-testid="stForm"], div[data-testid="stVerticalBlockBordered"] {
        width: 100% !important;
    }
    .custom-barcode-box {
        border: 2px solid #007bff;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        width: 100%;
        box-sizing: border-box;
        background-color: white;
        margin-top: 5px;
    }
    .stButton button {
        width: 100% !important;
    }
    [data-testid="stElementToolbar"] { display: none !important; }
    div[data-testid="stDataFrame"] { width: 100% !important; }
    div[data-testid="stDataFrame"] th div, div[data-testid="stDataFrame"] div[role="gridcell"] > div {
        justify-content: center !important;
        text-align: center !important;
    }
    [data-testid="stDataFrame"]::after {
        content: ''; position: absolute; top: 0; left: 0; right: 0; height: 38px;
        background: rgba(0,0,0,0); z-index: 999; cursor: default;
    }
    </style>
    """, unsafe_allow_html=True)

# 안내 팝업창 함수
@st.dialog("알림")
def show_nav_alert(message):
    st.write(f"#### {message}")
    if st.button("확인", use_container_width=True):
        st.rerun()

# [신규] 명단 삭제 확인 팝업
@st.dialog("삭제 확인")
def confirm_user_delete(to_delete_list):
    st.markdown("#### 정말 삭제 하시겠습니까??")
    st.write(f"선택한 {len(to_delete_list)}명의 명단을 삭제합니다.")
    c1, c2 = st.columns(2)
    if c1.button("예", use_container_width=True, type="primary"):
        # 실제 삭제 로직 수행
        df_u = pd.read_csv(USER_FILE)
        df_u = df_u[~df_u['사번'].astype(str).isin([str(x) for x in to_delete_list])]
        df_u.to_csv(USER_FILE, index=False, encoding='utf-8-sig')
        st.rerun()
    if c2.button("아니오", use_container_width=True):
        st.rerun()

# 초기화 확인 팝업 (식수 내역)
@st.dialog("초기화 확인")
def confirm_reset():
    st.markdown("#### 정말 초기화 할꺼야?")
    st.write("초기화하면 신청 내역이 전부 날아가!")
    c1, c2 = st.columns(2)
    if c1.button("예", use_container_width=True, type="primary"):
        if os.path.exists(MEAL_FILE): os.remove(MEAL_FILE)
        st.rerun()
    if c2.button("아니오", use_container_width=True): st.rerun()

def generate_barcode(data):
    try:
        EAN = barcode.get_barcode_class('code128')
        ean = EAN(str(data), writer=ImageWriter())
        buffer = BytesIO()
        ean.write(buffer, options={"module_height": 7.0, "font_size": 0, "text_distance": 0.0, "write_text": False}) 
        return base64.b64encode(buffer.getvalue()).decode()
    except: return ""

def load_data(file_name, columns):
    if os.path.exists(file_name):
        try: return pd.read_csv(file_name)
        except: return pd.DataFrame(columns=columns)
    return pd.DataFrame(columns=columns)

def save_data(df, file_name):
    df.to_csv(file_name, index=False, encoding='utf-8-sig')

df_meal = load_data(MEAL_FILE, ['날짜', '병동', '사번', '이름', '신청식사', '신청시간'])
df_user = load_data(USER_FILE, ['사번', '이름', '병동', '등록일'])

with st.sidebar:
    st.write("### 메뉴 선택")
    menu = st.pills("메뉴", ["예약하기", "관리자"], default="예약하기", label_visibility="collapsed")

if menu == "예약하기":
    st.subheader("TakeOut") 
    with st.form("meal_form", clear_on_submit=True):
        input_date = st.date_input("날짜", value=datetime.today()+timedelta(days=1))
        input_id = st.text_input("사번 입력", placeholder="사번을 입력하세요")
        st.write("식사 선택")
        input_meal = st.pills("식사 선택", ["조식", "중식", "석식"], selection_mode="multi", label_visibility="collapsed")
        if st.form_submit_button("예약 등록", use_container_width=True):
            if not input_id or not input_meal: st.warning("빈칸을 채워줘!")
            else:
                user_info = df_user[df_user['사번'].astype(str) == str(input_id)]
                if user_info.empty: st.error("등록되지 않은 사번이야!")
                else:
                    u_name = user_info.iloc[0]['이름']; u_ward = user_info.iloc[0]['병동']
                    meal_str = ", ".join(input_meal)
                    new_meal = pd.DataFrame({'날짜': [input_date.strftime('%Y-%m-%d')], '병동': [u_ward], '사번': [input_id], '이름': [u_name], '신청식사': [meal_str], '신청시간': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]})
                    df_meal = pd.concat([df_meal, new_meal], ignore_index=True)
                    save_data(df_meal, MEAL_FILE)
                    st.success(f"{u_name} 선생님 예약 완료!")

    st.markdown("<br>", unsafe_allow_html=True)
    st.write("### 도시락 수령 바코드")
    today_str = (datetime.today() + timedelta(days=1)).strftime('%Y-%m-%d')
    today_meals = df_meal[df_meal['날짜'] == today_str].reset_index(drop=True)

    if not today_meals.empty:
        if 'barcode_idx' not in st.session_state: st.session_state.barcode_idx = 0
        b_col1, b_col2, b_col3 = st.columns([1, 2, 1])
        with b_col1:
            if st.button("이전"):
                if st.session_state.barcode_idx > 0:
                    st.session_state.barcode_idx -= 1
                    st.rerun()
                else:
                    show_nav_alert("다음 버튼을 눌러 주세요. 선생님!")
        with b_col2:
            st.markdown(f"<div style='text-align:center; font-weight:bold; font-size:20px; padding-top:5px;'>{st.session_state.barcode_idx + 1} / {len(today_meals)}</div>", unsafe_allow_html=True)
        with b_col3:
            if st.button("다음"):
                if st.session_state.barcode_idx < len(today_meals) - 1:
                    st.session_state.barcode_idx += 1
                    st.rerun()
                else:
                    show_nav_alert("예약 리스트를 모두 찍으셨습니다. 선생님!")

        current_row = today_meals.iloc[st.session_state.barcode_idx]
        barcode_base64 = generate_barcode(current_row['사번'])
        st.markdown(f"""
            <div class="custom-barcode-box">
                <h3 style='margin:0;'>{current_row['이름']} ({current_row['사번']})</h3>
                <div style='margin-bottom: 10px;'></div>
                <img src="data:image/png;base64,{barcode_base64}" style="width:100%; max-width:280px; height:80px;">
            </div>
        """, unsafe_allow_html=True)
    else:
        st.info("예약된 내역이 없어!")

    st.markdown("<hr>", unsafe_allow_html=True)
    st.write("### 오늘의 신청 현황")
    if not df_meal.empty:
        st.dataframe(df_meal, use_container_width=True, hide_index=True)

# --- [2. 관리자 화면] ---
elif menu == "관리자":
    st.subheader("관리자 모드")
    if "admin_auth" not in st.session_state: st.session_state.admin_auth = False
    
    if not st.session_state.admin_auth:
        with st.form("admin_login"):
            pw = st.text_input("패스워드", type="password", placeholder="패스워드 입력")
            if st.form_submit_button("로그인", use_container_width=True):
                if pw == ADMIN_PASSWORD:
                    st.session_state.admin_auth = True
                    st.rerun()
                else:
                    st.error("비밀번호 확인!")
    
    if st.session_state.admin_auth:
        if st.button("로그아웃", use_container_width=True):
            st.session_state.admin_auth = False
            st.rerun()
            
        tab1, tab2 = st.tabs(["데이터 관리", "선생님 명단 관리"])
        with tab1:
            st.download_button("내역 다운로드", data=df_meal.to_csv().encode('utf-8-sig'), file_name="meal_list.csv", use_container_width=True)
            if st.button("내역 초기화", use_container_width=True): confirm_reset()
        with tab2:
            if st.button("선생님 신규 등록"): st.session_state.show_add = not st.session_state.get('show_add', False)
            if st.session_state.get('show_add', False):
                with st.form("reg_form", clear_on_submit=True):
                    reg_name = st.text_input("이름"); reg_id = st.text_input("사번")
                    reg_ward = st.selectbox("소속", ["NICU", "PICU", "SICU", "ER"])
                    if st.form_submit_button("등록 완료", use_container_width=True):
                        if reg_name and reg_id:
                            new_u = pd.DataFrame({'사번':[reg_id], '이름':[reg_name], '병동':[reg_ward], '등록일':[datetime.now().strftime('%Y-%m-%d')]})
                            df_user = pd.concat([df_user, new_u], ignore_index=True)
                            save_data(df_user, USER_FILE); st.rerun()
            if not df_user.empty:
                display_df = df_user.copy()
                display_df['사번_숫자'] = pd.to_numeric(display_df['사번'], errors='coerce') 
                display_df = display_df.sort_values(by=['사번_숫자', '사번']).drop(columns=['사번_숫자']).reset_index(drop=True)
                display_df.insert(0, 'No', range(1, len(display_df) + 1))
                display_df.insert(0, '선택', False)
                
                edited_df = st.data_editor(
                    display_df[['선택', 'No', '병동', '이름', '사번', '등록일']],
                    hide_index=True, use_container_width=True,
                    column_config={
                        "선택": st.column_config.CheckboxColumn("선택", width=75),
                        "No": st.column_config.TextColumn("No", width=50),
                        "병동": st.column_config.TextColumn("소속", width=100),
                        "이름": st.column_config.TextColumn("이름", width=100),
                        "사번": st.column_config.TextColumn("사번", width=100),
                        "등록일": st.column_config.TextColumn("등록일", width=120)
                    },
                    disabled=["No", "병동", "이름", "사번", "등록일"]
                )
                if st.button("선택 삭제", type="primary"):
                    to_delete = edited_df[edited_df['선택'] == True]['사번'].tolist()
                    if to_delete:
                        confirm_user_delete(to_delete) # 삭제 확인 팝업 호출
                    else:
                        st.warning("삭제할 명단을 선택해줘!")