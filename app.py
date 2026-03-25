import streamlit as st
import boto3
import uuid
import random
import json
from datetime import datetime

AGENT_ID       = "7JLRVFSH60"
AGENT_ALIAS_ID = "THDIPRWJIM"
REGION         = "us-east-1"
TABLE_NAME     = "fats-users"

st.set_page_config(
    page_title = "FATS — First Aid Training",
    page_icon  = "🚑",
    layout     = "wide"
)

ADJECTIVES = [
    "Brave", "Quick", "Calm", "Swift",
    "Bold", "Cool", "Sharp", "Steady",
    "Alert", "Smart", "Safe", "Ready"
]

ROLES = [
    "Medic", "Rescuer", "Helper", "Aider",
    "Trainer", "Responder", "Guardian",
    "Lifesaver", "Hero", "Cadet"
]

SCENARIOS = {
    "1": {"name": "Road Accident",    "icon": "🚗"},
    "2": {"name": "Fracture & Bone",  "icon": "🦴"},
    "3": {"name": "Bleeding Control", "icon": "🩸"},
    "4": {"name": "Unconscious/CPR",  "icon": "😵"},
    "5": {"name": "Burns & Scalds",   "icon": "🔥"},
    "6": {"name": "Choking",          "icon": "😮"},
}

st.markdown("""
<style>
.header-box {
    background: #c0392b;
    padding: 16px 24px;
    border-radius: 12px;
    color: white;
    margin-bottom: 16px;
}
.disclaimer {
    background: #fff3cd;
    border: 1px solid #f0ad4e;
    border-radius: 8px;
    padding: 10px 16px;
    font-size: 13px;
    color: #7d5a00;
    margin-bottom: 16px;
}
.id-display {
    background: #eaf3de;
    border: 1px solid #639922;
    border-radius: 10px;
    padding: 16px;
    text-align: center;
    margin-bottom: 16px;
}
.emergency-strip {
    background: #c0392b;
    color: white;
    text-align: center;
    padding: 8px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: bold;
    margin-top: 16px;
}
.suggest-box {
    background: #eaf3fb;
    border: 1px solid #b5d4f4;
    border-radius: 8px;
    padding: 12px 16px;
    font-size: 13px;
    color: #0c447c;
    margin-bottom: 16px;
}
</style>
""", unsafe_allow_html=True)


def generate_username():
    adj  = random.choice(ADJECTIVES)
    role = random.choice(ROLES)
    num  = random.randint(1, 999)
    return f"{adj}{role}{num}"


def get_table():
    db = boto3.resource("dynamodb", region_name=REGION)
    return db.Table(TABLE_NAME)


def save_user(user_id, data):
    try:
        data["user_id"] = user_id
        get_table().put_item(Item=data)
    except Exception as e:
        st.error(f"Save error: {e}")


def load_user(user_id):
    try:
        result = get_table().get_item(
            Key={"user_id": user_id.strip()}
        )
        return result.get("Item", None)
    except:
        return None


def update_score(user_id, scenario, score):
    try:
        user = load_user(user_id)
        if user:
            if "scores" not in user:
                user["scores"] = {}
            user["scores"][scenario] = score
            user["sessions"] = int(
                user.get("sessions", 0)
            ) + 1
            user["last_seen"] = str(
                datetime.now().date()
            )
            if score < 30:
                weak = scenario.replace("_", " ")
                if "weak_areas" not in user:
                    user["weak_areas"] = []
                if weak not in user["weak_areas"]:
                    user["weak_areas"].append(weak)
            save_user(user_id, user)
    except:
        pass


def call_agent(user_input, user=None):
    try:
        if user:
            weak   = ", ".join(
                user.get("weak_areas", [])
            ) or "none yet"
            scores = json.dumps(
                user.get("scores", {})
            )
            prof   = user.get("profession", "")
            city   = user.get("city", "")
            context = (
                f"[User: {user.get('user_id','')}, "
                f"Profession: {prof}, "
                f"City: {city}, "
                f"Weak areas: {weak}, "
                f"Scores: {scores}] "
            )
            user_input = context + user_input

        client = boto3.client(
            "bedrock-agent-runtime",
            region_name=REGION
        )
        response = client.invoke_agent(
            agentId      = AGENT_ID,
            agentAliasId = AGENT_ALIAS_ID,
            sessionId    = st.session_state.session_id,
            inputText    = user_input
        )
        full = ""
        for event in response["completion"]:
            if "chunk" in event:
                full += event["chunk"][
                    "bytes"
                ].decode("utf-8")
        return full

    except Exception as e:
        return f"Error: {str(e)}"


def init_session():
    defaults = {
        "logged_in"       : False,
        "user_id"         : None,
        "messages"        : [],
        "session_id"      : str(uuid.uuid4()),
        "current_scenario": None,
        "score"           : 0,
        "decisions"       : 0,
        "started"         : False,
        "new_username"    : generate_username(),
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def render_login():
    st.markdown(
        '<div class="header-box">'
        '<h2 style="margin:0;color:white">'
        '🚑 FATS</h2>'
        '<p style="margin:4px 0 0;opacity:0.9;'
        'font-size:14px">'
        'First Aid Training Simulator'
        '</p></div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="disclaimer">⚠️ This is a '
        '<strong>fictional training simulator'
        '</strong>. Not real medical advice. '
        'In real emergencies call '
        '<strong>112</strong> or '
        '<strong>108</strong>.</div>',
        unsafe_allow_html=True
    )

    tab1, tab2 = st.tabs([
        "🆕 New Trainee",
        "🔄 Returning Trainee"
    ])

    with tab1:
        username = st.session_state.new_username
        st.markdown(
            f'<div class="id-display">'
            f'<div style="font-size:13px;'
            f'color:#3b6d11;margin-bottom:6px">'
            f'YOUR TRAINING ID</div>'
            f'<div style="font-size:26px;'
            f'font-weight:bold;color:#27500a">'
            f'🦸 {username}</div>'
            f'<div style="font-size:12px;'
            f'color:#3b6d11;margin-top:6px">'
            f'📸 Screenshot or write this down'
            f'</div></div>',
            unsafe_allow_html=True
        )

        if st.button("🔄 Generate new ID"):
            st.session_state.new_username = (
                generate_username()
            )
            st.rerun()

        profession = st.selectbox(
            "Your profession (optional)",
            ["Select...", "Teacher", "Driver",
             "Parent", "Student",
             "Office worker", "Doctor/Nurse",
             "Other"]
        )
        city = st.text_input(
            "Your city (optional)",
            placeholder="e.g. Pune, Mumbai, Delhi"
        )

        if st.button(
            "Start Training →",
            type="primary",
            use_container_width=True
        ):
            save_user(username, {
                "user_id"   : username,
                "profession": profession,
                "city"      : city,
                "scores"    : {},
                "weak_areas": [],
                "sessions"  : 0,
                "joined"    : str(
                    datetime.now().date()
                ),
                "last_seen" : str(
                    datetime.now().date()
                )
            })
            st.session_state.user_id   = username
            st.session_state.logged_in = True
            st.rerun()

    with tab2:
        returning_id = st.text_input(
            "Your Training ID",
            placeholder="e.g. BraveMedic42"
        )
        if st.button(
            "Resume Training →",
            type="primary",
            use_container_width=True
        ):
            if returning_id:
                user = load_user(returning_id)
                if user:
                    st.session_state.user_id   = (
                        returning_id
                    )
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error(
                        "ID not found. "
                        "Check spelling and try again."
                    )
            else:
                st.warning(
                    "Please enter your training ID"
                )


def render_sidebar(user):
    with st.sidebar:
        uid = st.session_state.user_id
        st.markdown(f"### 🦸 {uid}")
        if user:
            prof = user.get("profession", "")
            city = user.get("city", "")
            if prof and prof != "Select...":
                st.caption(f"{prof} · {city}")
            st.caption(
                f"{int(user.get('sessions', 0))}"
                f" sessions completed"
            )

        st.markdown("---")
        st.markdown("#### Choose Scenario")

        for key, sc in SCENARIOS.items():
            if st.button(
                f"{sc['icon']} {sc['name']}",
                key=f"sc_{key}",
                use_container_width=True
            ):
                sc_name = SCENARIOS[key]["name"]
                opening = (
                    f"Start a new {sc_name} "
                    f"simulation. First describe "
                    f"a vivid fictional scene with "
                    f"characters, location and what "
                    f"happened. Then ask me what "
                    f"I would do first."
                )
                st.session_state.current_scenario = key
                st.session_state.session_id = (
                    str(uuid.uuid4())
                )
                st.session_state.messages  = []
                st.session_state.score     = 0
                st.session_state.decisions = 0
                st.session_state.started   = True
                response = call_agent(opening, user)
                st.session_state.messages.append({
                    "role"   : "assistant",
                    "content": response
                })
                st.rerun()

        if user and user.get("scores"):
            st.markdown("---")
            st.markdown("#### Your Progress")
            for sc_key, score in user[
                "scores"
            ].items():
                name = SCENARIOS.get(
                    sc_key, {}
                ).get("name", sc_key)
                pct = int(
                    (int(score) / 50) * 100
                )
                st.markdown(
                    f"**{name}**: {score}/50"
                )
                st.progress(pct / 100)

        st.markdown("---")
        st.markdown(
            '<div class="emergency-strip">'
            '🚨 Real Emergency?<br>'
            'Call 112 or 108 immediately'
            '</div>',
            unsafe_allow_html=True
        )

        if st.button(
            "🚪 Log Out",
            use_container_width=True
        ):
            for k in list(
                st.session_state.keys()
            ):
                del st.session_state[k]
            st.rerun()


def render_welcome_back(user):
    uid      = st.session_state.user_id
    sessions = int(user.get("sessions", 0))
    scores   = user.get("scores", {})
    weak     = user.get("weak_areas", [])
    best     = max(
        [int(v) for v in scores.values()]
    ) if scores else 0

    st.markdown(f"### Welcome back {uid}! 👋")
    st.caption(
        f"{user.get('profession', '')} · "
        f"{user.get('city', '')} · "
        f"{sessions} sessions completed"
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Sessions", sessions)
    col2.metric("Best Score", f"{best}/50")
    col3.metric("Completed", len(scores))

    if weak:
        st.markdown(
            '<div class="suggest-box">'
            '🎯 <strong>Suggested for today'
            '</strong><br>'
            f'Weak areas: '
            f'<strong>{", ".join(weak)}'
            f'</strong>. '
            f'Let us work on those today!'
            '</div>',
            unsafe_allow_html=True
        )

    st.markdown(
        "#### Choose a scenario from "
        "the sidebar 👈"
    )


def render_chat(user):
    sc = SCENARIOS.get(
        st.session_state.current_scenario, {}
    )

    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(
            f"#### {sc.get('icon', '')} "
            f"{sc.get('name', '')} Simulation"
        )
    with col2:
        st.metric(
            "Score",
            f"{st.session_state.score}/50"
        )

    st.caption(
        f"Decision {st.session_state.decisions}"
        f" of 5 · fictional scenario"
    )
    st.divider()

    for msg in st.session_state.messages:
        if msg["role"] == "user":
            with st.chat_message("user"):
                st.write(msg["content"])
        else:
            with st.chat_message(
                "assistant", avatar="🚑"
            ):
                st.markdown(msg["content"])

    user_input = st.chat_input(
        "Type your answer here..."
    )

    if user_input:
        st.session_state.messages.append({
            "role"   : "user",
            "content": user_input
        })

        with st.spinner("FATS is thinking..."):
            response = call_agent(
                user_input, user
            )

        low = response.lower()
        if any(w in low for w in [
            "correct", "well done",
            "exactly right", "great"
        ]):
            st.session_state.score     += 10
            st.session_state.decisions += 1
        elif any(w in low for w in [
            "partially", "almost",
            "close", "good try"
        ]):
            st.session_state.score     += 5
            st.session_state.decisions += 1
        elif any(w in low for w in [
            "wrong", "incorrect", "missed"
        ]):
            st.session_state.decisions += 1

        if st.session_state.decisions >= 5:
            update_score(
                st.session_state.user_id,
                st.session_state.current_scenario,
                st.session_state.score
            )

        st.session_state.messages.append({
            "role"   : "assistant",
            "content": response
        })
        st.rerun()


def main():
    init_session()

    if not st.session_state.logged_in:
        render_login()
        return

    user = load_user(st.session_state.user_id)
    render_sidebar(user)

    st.markdown(
        '<div class="header-box">'
        '<h3 style="margin:0;color:white">'
        '🚑 FATS — First Aid Training Simulator'
        '</h3>'
        '<p style="margin:4px 0 0;opacity:0.9;'
        'font-size:13px">'
        'Interactive Emergency Preparedness '
        'Training</p></div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="disclaimer">⚠️ '
        '<strong>Training simulator only.'
        '</strong> Not real medical advice. '
        'In real emergencies call '
        '<strong>112</strong> or '
        '<strong>108</strong>.</div>',
        unsafe_allow_html=True
    )

    if not st.session_state.started:
        if user and int(
            user.get("sessions", 0)
        ) > 0:
            render_welcome_back(user)
        else:
            st.markdown("### Welcome to FATS! 👋")
            st.markdown(
                "Choose a scenario from "
                "the sidebar to begin! 👈"
            )
            cols = st.columns(3)
            for i, (k, sc) in enumerate(
                SCENARIOS.items()
            ):
                with cols[i % 3]:
                    st.info(
                        f"{sc['icon']} "
                        f"**{sc['name']}**"
                    )
    else:
        render_chat(user)

    st.markdown(
        '<div style="text-align:center;'
        'font-size:11px;color:#999;'
        'margin-top:24px">'
        'FATS v1.0 · Educational simulator · '
        'Not for medical use · '
        'Powered by AWS Bedrock'
        '</div>',
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()