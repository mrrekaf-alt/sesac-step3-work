import streamlit as st

from api_client import APIError, request


st.caption("MIDNIGHT STUDIO · VIRTUAL IDOL")
st.title("아이돌의 작업실")
st.write("로그인하고 아이돌과 대화해 보세요.")

login_tab, signup_tab = st.tabs(["로그인", "팬 가입"])

with login_tab:
    with st.form("login_form"):
        username = st.text_input("아이디", key="login_username")
        password = st.text_input("비밀번호", type="password", key="login_password")
        login_clicked = st.form_submit_button("로그인", use_container_width=True)
    if login_clicked:
        try:
            result = request(
                "POST",
                "/auth/login",
                json={"username": username, "password": password},
            )
        except APIError as error:
            st.error(error.message)
        else:
            st.session_state["access_token"] = result["access_token"]
            st.rerun()

with signup_tab:
    with st.form("signup_form"):
        new_username = st.text_input("아이디", key="signup_username")
        nickname = st.text_input("닉네임", key="signup_nickname")
        new_password = st.text_input(
            "비밀번호", type="password", key="signup_password"
        )
        signup_clicked = st.form_submit_button("가입하기", use_container_width=True)
    if signup_clicked:
        try:
            request(
                "POST",
                "/auth/signup",
                json={
                    "username": new_username,
                    "password": new_password,
                    "nickname": nickname,
                },
            )
        except APIError as error:
            st.error(error.message)
        else:
            st.success("가입했습니다. 로그인 탭에서 입장해 주세요.")
