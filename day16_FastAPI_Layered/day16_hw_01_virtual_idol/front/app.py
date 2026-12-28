import streamlit as st

from api_client import APIError, request


st.set_page_config(
    page_title="MIDNIGHT STUDIO",
    page_icon="🎧",
    layout="wide",
)

token = st.session_state.get("access_token")
member = None
if token:
    try:
        member = request("GET", "/members/me", token=token)
    except APIError as error:
        if error.status_code == 401:
            st.session_state.pop("access_token", None)
            st.warning("로그인이 만료되었습니다. 다시 로그인해 주세요.")
        else:
            st.error(error.message)
            st.stop()

st.session_state["member"] = member
if member is None:
    page = st.navigation([st.Page("login.py", title="로그인", icon="🔐")])
else:
    pages = [st.Page("fan.py", title="팬 페이지", icon="🎧", default=True)]
    if member["role"] == "manager":
        pages.append(st.Page("manager.py", title="매니저 페이지", icon="🗓️"))
    page = st.navigation(pages)
    with st.sidebar:
        st.caption(f"{member['nickname']} · {member['role']}")
        if st.button("로그아웃", use_container_width=True):
            st.session_state.pop("access_token", None)
            st.session_state.pop("member", None)
            st.rerun()

page.run()
