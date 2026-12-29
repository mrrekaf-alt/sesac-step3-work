import streamlit as st

from api_client import APIError, media_url, request, stream_message


def queue_message():
    number = st.session_state["fan_idol_number"]
    message = st.session_state[f"chat_{number}"]
    if message and message.strip() and not st.session_state.get("chat_busy"):
        st.session_state["pending_chat"] = {"idol_number": number, "message": message}
        st.session_state["chat_busy"] = True
        st.session_state.pop("interrupted_chat", None)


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
    disabled=st.session_state.get("chat_busy", False),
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

    interrupted = st.session_state.get("interrupted_chat")
    if interrupted and interrupted["idol_number"] == idol_number:
        if len(history) <= interrupted["history_count"]:
            with st.chat_message("user"):
                st.write(interrupted["message"])
            with st.chat_message("assistant"):
                st.write(interrupted["reply"])
        st.warning(interrupted["error"])

    live_area = st.container()
    st.chat_input(
        f"{profile['name']}에게 메시지 보내기", key=f"chat_{idol_number}",
        on_submit=queue_message, submit_mode="disable",
        disabled=st.session_state.get("chat_busy", False),
    )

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
                        disabled=st.session_state.get("chat_busy", False),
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

pending = st.session_state.get("pending_chat")
if pending:
    reply = ""
    try:
        with live_area:
            with st.chat_message("user"):
                st.write(pending["message"])
            with st.chat_message("assistant"):
                status = st.status("답변을 준비하고 있습니다", expanded=False)
                answer_slot = st.empty()
                photo_slot = st.empty()
                for event, data in stream_message(pending["idol_number"], pending["message"], token):
                    if event == "status":
                        status.update(label=data["message"], state="running")
                        if data["tool"] == "send_photo":
                            status.write("완성되면 이 대화에 보여드릴게요.")
                    elif event == "token":
                        reply += data["text"]
                        answer_slot.markdown(reply)
                    elif event == "done":
                        photo = media_url(data["photo_url"])
                        if photo:
                            photo_slot.image(photo, width=380)
                        status.update(label="응답을 받았습니다", state="complete", expanded=False)
    except APIError as error:
        st.session_state["interrupted_chat"] = {
            **pending, "reply": reply, "history_count": len(history),
            "error": error.message,
        }
        if error.status_code == 401:
            st.session_state.pop("access_token", None)
            st.session_state.pop("interrupted_chat", None)
            st.session_state["login_notice"] = "로그인이 만료되었습니다. 다시 로그인해 주세요."
        status.update(label="응답이 중단되었습니다", state="error")
    finally:
        st.session_state.pop("pending_chat", None)
        st.session_state["chat_busy"] = False
    st.rerun()
