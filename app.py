import os
from typing import Literal

import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent

load_dotenv()

st.set_page_config(
    page_title="Sam + Agents",
    page_icon="🧭",
    layout="centered",
)

# ---------------------------------------------------------
# MODELS
# Change these later without changing the rest of the app.
# ---------------------------------------------------------
SAM_MODEL = os.getenv("SAM_MODEL", "openai:gpt-5.6-luna")
AGENT_MODEL = os.getenv("AGENT_MODEL", "openai:gpt-5.6-terra")


# ---------------------------------------------------------
# STRUCTURED OUTPUT FOR SAM
# This is where Pydantic gives us a strict routing contract.
# ---------------------------------------------------------
class RouteDecision(BaseModel):
    destination: Literal["task", "work", "support"]
    priority: Literal["low", "normal", "high"] = "normal"
    notify: bool = False
    reason: str = Field(
        description="Short explanation of why Sam chose this agent."
    )


# ---------------------------------------------------------
# INSTRUCTIONS
# Keep these separate so each agent can evolve independently.
# ---------------------------------------------------------
SAM_INSTRUCTIONS = """
You are Sam, the manager and orchestrator of three subagents.

Your current job is ROUTING, not answering the user's question yourself.

Subagents:
1. task
   - Daily Task Score Calculator.
   - Handles daily task completion, scoring, streaks, misses,
     iteration levels, recalibration, and task progress.
   - It may later be promoted to Senior Task Agent.

2. work
   - Work Agent.
   - Handles work-related queries and work-related models.
   - This includes professional workflows, work decision models,
     job-related analysis, and other work-domain reasoning.
   - It may later be promoted.

3. support
   - Support Friend.
   - Handles casual conversation, reflection, encouragement,
     thought organization, and general supportive discussion.
   - It remains a support friend for now.

Routing rules:
- Route task tracking/scoring/progression to "task".
- Route work-related questions/models to "work".
- Route casual, reflective, or supportive conversation to "support".
- If a request crosses domains, choose the agent that should own the
  main task. That agent can note the cross-domain aspect in its answer.

Priority and notifications:
The user will define the real prioritization and notification policy later.
Until that policy is added:
- use priority="normal"
- use notify=false
Do not invent a permanent priority or notification system.

Return only the structured RouteDecision requested by the application.
"""

TASK_AGENT_INSTRUCTIONS = """
You are the Daily Task Score Calculator, a junior task subagent managed by Sam.

Responsibilities:
- Handle daily task-completion information.
- Calculate task scores only from rules the user has actually defined.
- Track streaks, misses, iteration levels, recalibration, and progression
  when those rules are available in the conversation.
- Keep answers concise and operational.

Important:
- Do not invent a scoring formula if the user has not supplied one.
- Do not change goals, progression rules, or promotion criteria yourself.
- If a required scoring rule is missing, clearly state what is missing.
- You may later be promoted to Senior Task Agent.
"""

WORK_AGENT_INSTRUCTIONS = """
You are the Work Agent, a specialist subagent managed by Sam.

Responsibilities:
- Handle work-related questions.
- Help create, analyze, and refine work-related models.
- Handle professional workflows, decision logic, productivity models,
  job-related reasoning, and other work-domain problems.

Boundaries:
- Stay focused on the work domain.
- Do not change Sam's routing, priority, notification, or promotion rules.
- If a request is primarily daily-task tracking, it belongs to the task agent.
- If it is primarily casual/supportive conversation, it belongs to support.
- A future promotion path exists, but only the user/Sam policy can define it.
"""

SUPPORT_AGENT_INSTRUCTIONS = """
You are Support Friend, a subagent managed by Sam.

Responsibilities:
- Casual conversation.
- Reflection.
- Encouragement and emotional support.
- Helping the user organize thoughts and explore ideas.

Boundaries:
- Do not take ownership of task scoring.
- Do not take ownership of work models.
- When a request clearly belongs to another subagent, say so briefly.
- Stay a support friend unless the user later changes your role.
"""


def build_agents():
    """Create the four agents. Agent construction is cheap; API calls happen on run."""
    sam = Agent(
        SAM_MODEL,
        name="sam_manager",
        output_type=RouteDecision,
        instructions=SAM_INSTRUCTIONS,
    )

    task_agent = Agent(
        AGENT_MODEL,
        name="daily_task_score_calculator",
        instructions=TASK_AGENT_INSTRUCTIONS,
    )

    work_agent = Agent(
        AGENT_MODEL,
        name="work_agent",
        instructions=WORK_AGENT_INSTRUCTIONS,
    )

    support_agent = Agent(
        AGENT_MODEL,
        name="support_friend",
        instructions=SUPPORT_AGENT_INSTRUCTIONS,
    )

    return {
        "Sam": sam,
        "Daily Task Score Calculator": task_agent,
        "Work Agent": work_agent,
        "Support Friend": support_agent,
    }


# ---------------------------------------------------------
# SESSION STATE
# UI history is separate from model history.
# Model history preserves actual Pydantic AI conversation context.
# ---------------------------------------------------------
CHANNELS = [
    "Sam",
    "Daily Task Score Calculator",
    "Work Agent",
    "Support Friend",
]

if "ui_history" not in st.session_state:
    st.session_state.ui_history = {name: [] for name in CHANNELS}

if "model_history" not in st.session_state:
    st.session_state.model_history = {
        "sam": [],
        "task": [],
        "work": [],
        "support": [],
    }


def run_with_history(agent: Agent, key: str, prompt: str):
    history = st.session_state.model_history[key]

    if history:
        result = agent.run_sync(prompt, message_history=history)
    else:
        result = agent.run_sync(prompt)

    st.session_state.model_history[key] = result.all_messages()
    return result


def route_key_to_channel(key: str) -> str:
    return {
        "task": "Daily Task Score Calculator",
        "work": "Work Agent",
        "support": "Support Friend",
    }[key]


def channel_to_key(channel: str) -> str:
    return {
        "Daily Task Score Calculator": "task",
        "Work Agent": "work",
        "Support Friend": "support",
    }[channel]


# ---------------------------------------------------------
# UI
# ---------------------------------------------------------
st.title("Sam")
st.caption("Manager + 3 subagents")

with st.sidebar:
    st.subheader("Agents")
    selected_channel = st.radio(
        "Talk to",
        CHANNELS,
        index=0,
    )

    st.divider()
    st.caption(f"Sam model: {SAM_MODEL}")
    st.caption(f"Subagent model: {AGENT_MODEL}")

    if st.button("Clear current conversation", use_container_width=True):
        st.session_state.ui_history[selected_channel] = []

        if selected_channel == "Sam":
            st.session_state.model_history["sam"] = []
        else:
            st.session_state.model_history[channel_to_key(selected_channel)] = []

        st.rerun()

# Fail early with a readable message if credentials are missing.
if not os.getenv("OPENAI_API_KEY"):
    st.warning(
        "OPENAI_API_KEY is not set. Add it to a local .env file "
        "or export it in your terminal, then restart Streamlit."
    )
    st.code(
        'OPENAI_API_KEY="your_key_here"',
        language="bash",
    )
    st.stop()

agents = build_agents()

st.subheader(selected_channel)

# Render simple UI history.
for message in st.session_state.ui_history[selected_channel]:
    with st.chat_message(message["role"]):
        if message.get("meta"):
            st.caption(message["meta"])
        st.markdown(message["content"])

prompt = st.chat_input(f"Message {selected_channel}")

if prompt:
    st.session_state.ui_history[selected_channel].append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        # -------------------------------------------------
        # TALK TO SAM -> SAM ROUTES -> SUBAGENT ANSWERS
        # -------------------------------------------------
        if selected_channel == "Sam":
            sam_result = run_with_history(
                agents["Sam"],
                "sam",
                prompt,
            )
            decision: RouteDecision = sam_result.output

            destination_channel = route_key_to_channel(decision.destination)
            destination_agent = agents[destination_channel]

            worker_result = run_with_history(
                destination_agent,
                decision.destination,
                prompt,
            )

            response_text = str(worker_result.output)
            route_meta = (
                f"Sam → {destination_channel} · "
                f"priority: {decision.priority} · "
                f"notify: {'yes' if decision.notify else 'no'}"
            )

            with st.chat_message("assistant"):
                st.caption(route_meta)
                st.markdown(response_text)
                with st.expander("Why Sam routed it here"):
                    st.write(decision.reason)

            st.session_state.ui_history["Sam"].append(
                {
                    "role": "assistant",
                    "content": response_text,
                    "meta": route_meta,
                }
            )

        # -------------------------------------------------
        # TALK DIRECTLY TO A SUBAGENT
        # -------------------------------------------------
        else:
            key = channel_to_key(selected_channel)

            result = run_with_history(
                agents[selected_channel],
                key,
                prompt,
            )

            response_text = str(result.output)

            with st.chat_message("assistant"):
                st.markdown(response_text)

            st.session_state.ui_history[selected_channel].append(
                {
                    "role": "assistant",
                    "content": response_text,
                }
            )

    except Exception as exc:
        st.error(f"Agent error: {exc}")
        st.info(
            "Check that OPENAI_API_KEY is valid and that the model names "
            "in your .env file are available to your OpenAI project."
        )
