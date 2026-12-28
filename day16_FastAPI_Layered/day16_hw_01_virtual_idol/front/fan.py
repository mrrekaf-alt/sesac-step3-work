import streamlit as st

from api_client import APIError, media_url, request


token = st.session_state.get("access_token")
if not token:
    st.warning("먼저 로그인해 주세요.")
    st.stop()

try:
    idols = request("GET", "/idols")["idols"]
except APIError as error:
    st.error(error.message)
    st.stop()

idol_numbers = [idol["idol_number"] for idol in idols]
names = {idol["idol_number"]: idol["name"] for idol in idols}
if not idol_numbers:
    st.info("등록된 아이돌이 없습니다.")
    st.stop()

idol_number = st.selectbox(
    "대화할 아이돌",
    idol_numbers,
    format_func=lambda number: names[number],
    index=idol_numbers.index(4) if 4 in idol_numbers else 0,
    key="fan_idol_number",
)

try:
    profile = request("GET", f"/idols/{idol_number}")
    history = request("GET", f"/idols/{idol_number}/messages", token=token)["messages"]
except APIError as error:
    st.error(error.message)
    st.stop()

portrait, introduction = st.columns([1, 3], gap="large")
with portrait:
    st.image(media_url(profile["image_url"]), width=240)
with introduction:
    if idol_number == 4:
        st.caption("MIDNIGHT STUDIO · COMPOSER")
    st.title(profile["name"])
    st.caption(profile["world"])
    st.write(profile["personality"])
    st.write(f"좋아하는 것: {', '.join(profile['likes'])}")

conversation, details = st.columns([2.3, 1], gap="large")
with conversation:
    st.subheader(f"{profile['name']}와 대화")
    if not history:
        st.info("첫 말을 건네 보세요.")
    for item in history:
        with st.chat_message("user" if item["speaker"] == "fan" else "assistant"):
            st.write(item["content"])
            photo = media_url(item["photo_url"])
            if photo:
                st.image(photo, width=380)

    message = st.chat_input(
        f"{profile['name']}에게 메시지 보내기", key=f"chat_{idol_number}"
    )
    if message:
        try:
            with st.spinner("답을 기다리는 중입니다. 사진은 1~3분 걸릴 수 있습니다."):
                request(
                    "POST",
                    f"/idols/{idol_number}/messages",
                    token=token,
                    json={"message": message},
                    timeout=240.0,
                )
        except APIError as error:
            st.error(error.message)
        else:
            st.rerun()

with details:
    schedule_tab, memory_tab = st.tabs(["일정", "메모"])
    with schedule_tab:
        try:
            schedules = request("GET", f"/idols/{idol_number}/schedules")["schedules"]
        except APIError as error:
            st.error(error.message)
        else:
            if not schedules:
                st.caption("등록된 일정이 없습니다.")
            for schedule in schedules:
                st.markdown(f"**{schedule['title']}**")
                st.caption(f"{schedule['starts_at']} · {schedule['kind']}")
    with memory_tab:
        try:
            memories = request(
                "GET", f"/idols/{idol_number}/memories", token=token
            )["memories"]
        except APIError as error:
            st.error(error.message)
        else:
            if not memories:
                st.caption("아직 남긴 메모가 없습니다.")
            for memory in memories:
                text_column, button_column = st.columns([4, 1])
                with text_column:
                    st.write(memory["content"])
                with button_column:
                    if st.button(
                        "삭제",
                        key=f"memory_{idol_number}_{memory['memory_id']}",
                        help="이 메모를 지웁니다.",
                    ):
                        try:
                            request(
                                "DELETE",
                                f"/idols/{idol_number}/memories/{memory['memory_id']}",
                                token=token,
                            )
                        except APIError as error:
                            st.error(error.message)
                        else:
                            st.rerun()
