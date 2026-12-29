from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

from api_client import APIError, request


member = st.session_state.get("member")
token = st.session_state.get("access_token")
if not token or not member or member["role"] != "manager":
    st.error("매니저 권한이 필요합니다.")
    st.stop()

st.caption("MIDNIGHT STUDIO · MANAGEMENT")
st.title("일정 관리")

try:
    idols = request("GET", "/idols")["idols"]
except APIError as error:
    st.error(error.message)
    st.stop()

idol_numbers = [idol["idol_number"] for idol in idols]
names = {idol["idol_number"]: idol["name"] for idol in idols}
idol_number = st.selectbox(
    "아이돌",
    idol_numbers,
    format_func=lambda number: names[number],
    index=idol_numbers.index(4) if 4 in idol_numbers else 0,
    key="manager_idol_number",
)

with st.form("schedule_form"):
    title = st.text_input("일정 이름", placeholder="예: 민수의 새벽 작곡 라이브")
    kind = st.selectbox("종류", ["라이브 방송", "팬미팅", "신곡 공개"])
    starts_day = st.date_input(
        "날짜", value=datetime.now(ZoneInfo("Asia/Seoul")).date() + timedelta(days=1)
    )
    starts_time = st.time_input("시각", value=time(20, 0))
    submitted = st.form_submit_button("일정 등록", use_container_width=True)

if submitted:
    starts_at = datetime.combine(starts_day, starts_time).strftime("%Y-%m-%dT%H:%M")
    try:
        request(
            "POST",
            "/manager/schedules",
            token=token,
            json={
                "idol_number": idol_number,
                "title": title,
                "kind": kind,
                "starts_at": starts_at,
            },
        )
    except APIError as error:
        st.error(f"일정을 등록하지 못했습니다: {error.message}")
    else:
        st.success("일정을 등록했습니다.")

st.subheader(f"{names[idol_number]}의 일정")
try:
    schedules = request("GET", f"/idols/{idol_number}/schedules")["schedules"]
except APIError as error:
    st.error(error.message)
else:
    if not schedules:
        st.info("등록된 일정이 없습니다.")
    for schedule in schedules:
        st.markdown(f"**{schedule['title']}**")
        st.caption(f"{schedule['starts_at']} · {schedule['kind']}")
