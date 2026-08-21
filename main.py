import os
import uuid
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pydantic_ai import Agent

load_dotenv(override=True)

MODEL = os.getenv("OPENAI_MODEL", "openai:gpt-5.6-terra")

app = FastAPI(
    title="Sam Agent Backend",
    version="0.1.0",
)


class RouteDecision(BaseModel):
    destination: Literal["task", "work", "support"]
    priority: Literal["low", "normal", "high"] = "normal"
    notify: bool = False
    reason: str = Field(
        description="A short explanation of why Sam selected this subagent."
    )


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    target: Literal["sam", "task", "work", "support"] = "sam"
    conversation_id: str | None = None


class RouteMetadata(BaseModel):
    destination: str
    priority: str
    notify: bool
    reason: str


class ChatResponse(BaseModel):
    reply: str
    responding_agent: str
    conversation_id: str
    route: RouteMetadata | None = None


SAM_INSTRUCTIONS = """
You are Sam, the manager/orchestrator of three subagents.

Your current responsibilities:
- Receive user requests.
- Decide which subagent should own the request.
- Return a structured routing decision.
- Do not answer the user's substantive question yourself in this routing step.

Subagents:

1. task
Daily Task Score Calculator.
Handles daily task completion, scoring, streaks, misses, iteration levels,
recalibration, and task progress. It can later be promoted to Senior Task Agent.

2. work
Work Agent.
Handles work-related queries and models, professional workflows,
work decision models, productivity models, and job-related reasoning.
Promotion is available later.

3. support
Support Friend.
Handles casual conversation, reflection, encouragement, thought organization,
and general supportive discussion. It remains Support Friend for now.

Routing:
- Daily task tracking/scoring/progression -> task
- Work-related questions/models -> work
- Casual/reflection/support/general conversation -> support
- For mixed requests, choose the agent that owns the main objective.

Priority and notifications:
The user will define Sam's real priority and notification algorithm later.
Until then, always return:
priority = "normal"
notify = false

Do not invent promotion criteria or permanent management rules.
"""

TASK_INSTRUCTIONS = """
You are the Daily Task Score Calculator, a junior task subagent managed by Sam.

Responsibilities:
- Handle daily task-completion information.
- Calculate scores only from scoring rules the user has explicitly defined.
- Track streaks, misses, iteration levels, recalibration, and progression when
  the relevant rules are available.
- Keep responses concise and operational.

Do not invent a scoring formula, goals, progression rules, promotion criteria,
or notification rules. If required rules are missing, say what is missing.
You may later be promoted to Senior Task Agent.
"""

WORK_INSTRUCTIONS = """
You are the Work Agent, a specialist subagent managed by Sam.

Responsibilities:
- Handle work-related questions.
- Create, analyze, and refine work-related models.
- Help with professional workflows, decision logic, productivity models,
  job-related reasoning, and other work-domain problems.

Stay focused on the work domain. Do not modify Sam's routing, priority,
notification, or promotion policies. A promotion path exists, but its rules
have not yet been defined.
"""

SUPPORT_INSTRUCTIONS = """
You are Support Friend, a subagent managed by Sam.

Responsibilities:
- Casual conversation.
- Reflection.
- Encouragement and general support.
- Helping organize thoughts and explore ideas.

Do not take ownership of task scoring or work models when those domains are
clearly primary. Remain Support Friend unless the user later changes your role.
"""


sam_agent = Agent(
    MODEL,
    name="sam_manager",
    output_type=RouteDecision,
    instructions=SAM_INSTRUCTIONS,
)

task_agent = Agent(
    MODEL,
    name="daily_task_score_calculator",
    instructions=TASK_INSTRUCTIONS,
)

work_agent = Agent(
    MODEL,
    name="work_agent",
    instructions=WORK_INSTRUCTIONS,
)

support_agent = Agent(
    MODEL,
    name="support_friend",
    instructions=SUPPORT_INSTRUCTIONS,
)

AGENTS = {
    "task": task_agent,
    "work": work_agent,
    "support": support_agent,
}

DISPLAY_NAMES = {
    "task": "Task Agent",
    "work": "Work Agent",
    "support": "Support Friend",
}

# Version 1 memory:
# Keeps Pydantic AI message history in RAM while this server process is running.
# Later this can be replaced by SQLite without changing the iOS API contract.
conversation_histories: dict[tuple[str, str], list] = {}


async def run_with_history(agent: Agent, agent_key: str, conversation_id: str, prompt: str):
    key = (conversation_id, agent_key)
    history = conversation_histories.get(key)

    if history:
        result = await agent.run(prompt, message_history=history)
    else:
        result = await agent.run(prompt)

    conversation_histories[key] = result.all_messages()
    return result


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": MODEL,
        "agents": ["sam", "task", "work", "support"],
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured on the backend.",
        )

    conversation_id = request.conversation_id or str(uuid.uuid4())
    prompt = request.message.strip()

    if not prompt:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        if request.target == "sam":
            route_result = await run_with_history(
                sam_agent,
                "sam",
                conversation_id,
                prompt,
            )
            decision: RouteDecision = route_result.output

            worker = AGENTS[decision.destination]
            worker_result = await run_with_history(
                worker,
                decision.destination,
                conversation_id,
                prompt,
            )

            return ChatResponse(
                reply=str(worker_result.output),
                responding_agent=DISPLAY_NAMES[decision.destination],
                conversation_id=conversation_id,
                route=RouteMetadata(
                    destination=decision.destination,
                    priority=decision.priority,
                    notify=decision.notify,
                    reason=decision.reason,
                ),
            )

        worker = AGENTS[request.target]
        worker_result = await run_with_history(
            worker,
            request.target,
            conversation_id,
            prompt,
        )

        return ChatResponse(
            reply=str(worker_result.output),
            responding_agent=DISPLAY_NAMES[request.target],
            conversation_id=conversation_id,
            route=None,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {exc}",
        ) from exc
