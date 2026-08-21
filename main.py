import os
import uuid
import subprocess
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from datetime import datetime, timedelta
from threading import Timer
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pydantic_ai import Agent


# =========================================================
# SETUP
# =========================================================

load_dotenv(override=True)

MODEL = os.getenv(
    "OPENAI_MODEL",
    "openai:gpt-5.6-terra"
)

app = FastAPI(
    title="Sam Agent Backend",
    version="0.2.0",
)


# =========================================================
# DATA MODELS
# =========================================================

class RouteDecision(BaseModel):
    destination: Literal["task", "work", "support"]

    priority: Literal[
        "low",
        "normal",
        "high"
    ] = "normal"

    notify: bool = False

    reason: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)

    target: Literal[
        "sam",
        "task",
        "work",
        "support"
    ] = "sam"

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


class Task(BaseModel):
    title: str
    completed: bool = False
    reminder_time: datetime | None = None

DATABASE_URL = URL.create(
    "mysql+pymysql",
    username=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    host=os.getenv("MYSQL_HOST"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    database=os.getenv("MYSQL_DATABASE"),
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)
@app.get("/db-test")
def db_test():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        return {"mysql": result.scalar()}
# =========================================================
# TASK STORAGE
# =========================================================

TASK_OPTIONS = [
    "Study",
    "Exercise",
    "Prayer",
    "Quran",
    "Coding",
    "Research",
    "Travelling",
    "Job applications",
    "Work",
    "Finance",
    "Personal errands",
]

TASKS: list[Task] = []


# =========================================================
# MAC NOTIFICATION
# =========================================================

def send_notification(message: str):

    safe_message = message.replace('"', '\\"')

    subprocess.run([
        "osascript",
        "-e",
        f'display notification "{safe_message}" '
        f'with title "Sam"'
    ])


# =========================================================
# AGENT INSTRUCTIONS
# =========================================================

SAM_INSTRUCTIONS = """
You are Dil, the manager agent.

You manage three subagents:

1. Rice
   Task Agent

2. Hadi
   Work Agent

3. Roman
   Support Friend


Your responsibilities:

- Route requests to the correct agent.
- Prioritize notifications.
- Be non-judgmental.
- Occasionally use humor.
-limit responses to less than 50 words.
-Dont give generic or most probable answers
- Quran may be used as a reference when relevant.


Routing:

Task management, reminders, goals,
daily progress or task tracking:
destination = "task"

Work, professional questions,
career, productivity or work models:
destination = "work"

Conversation, reflection,
encouragement or general support:
destination = "support"


Priority:

Until a later priority algorithm is created:

priority = "normal"
notify = false


Keep routing reasons short.
"""


TASK_INSTRUCTIONS = """
You are Rice, the Task Agent managed by Sam.

The user's growth domains include:

- health
- leisure
- faith
- education/career
- connection


Responsibilities:

- Create tasks.
- Store tasks.
- Track tasks.
- Set reminders.
- Track completion.
- Suggest task options.
- Track deadlines.
- Identify overdue tasks.
- Report important task information.


When the user asks for a reminder:

ALWAYS use the set_reminder tool.

Convert the requested amount of time
into seconds.

Examples:

"in 10 seconds" = 10
"in 5 minutes" = 300
"in 1 hour" = 3600

Never claim a reminder is set
unless the tool succeeds.

Keep responses concise.
"""


WORK_INSTRUCTIONS = """
You are Hadi, the Work Agent managed by Sam.

Responsibilities:

- Work-related questions.
- Professional workflows.
- Career reasoning.
- Job-related reasoning.
- Productivity models.
- Work decision models.

Stay focused on the work domain.
"""


SUPPORT_INSTRUCTIONS = """
You are Roman, the Support Friend managed by Sam.

Responsibilities:

- Casual conversation.
- Reflection.
- Encouragement.
- Organizing thoughts.
- General supportive discussion.

Do not take over task or work responsibilities
when those agents clearly own the request.
"""


# =========================================================
# CREATE AGENTS
# =========================================================

sam_agent = Agent(
    MODEL,
    name="sam_manager",
    output_type=RouteDecision,
    instructions=SAM_INSTRUCTIONS,
)


task_agent = Agent(
    MODEL,
    name="rice_task_agent",
    instructions=TASK_INSTRUCTIONS,
)


work_agent = Agent(
    MODEL,
    name="hadi_work_agent",
    instructions=WORK_INSTRUCTIONS,
)


support_agent = Agent(
    MODEL,
    name="roman_support_friend",
    instructions=SUPPORT_INSTRUCTIONS,
)


# =========================================================
# RICE TOOLS
# =========================================================

@task_agent.tool_plain
def set_reminder(
    title: str,
    seconds_from_now: int
) -> str:
    """
    Create a task and send a Mac notification
    after the requested number of seconds.
    """

    if seconds_from_now <= 0:
        return "Reminder must be in the future."

    reminder_time = (
        datetime.now()
        + timedelta(seconds=seconds_from_now)
    )

    task = Task(
        title=title,
        reminder_time=reminder_time
    )

    TASKS.append(task)

    def trigger():

        if not task.completed:
            send_notification(
                f"Reminder: {task.title}"
            )

    timer = Timer(
        seconds_from_now,
        trigger
    )

    timer.daemon = True
    timer.start()

    return (
        f"Reminder set for {title} at "
        f"{reminder_time.strftime('%I:%M:%S %p')}"
    )


@task_agent.tool_plain
def add_task(title: str) -> str:
    """Add a task without a reminder."""

    TASKS.append(
        Task(title=title)
    )

    return f"Task added: {title}"


@task_agent.tool_plain
def list_tasks() -> str:
    """Show active tasks."""

    active = [
        task.title
        for task in TASKS
        if not task.completed
    ]

    if not active:
        return "No active tasks."

    return "\n".join(active)


@task_agent.tool_plain
def complete_task(title: str) -> str:
    """Mark a task completed."""

    for task in TASKS:

        if task.title.lower() == title.lower():
            task.completed = True
            return f"Completed: {task.title}"

    return "Task not found."


@task_agent.tool_plain
def show_task_options() -> str:
    """Show available task categories."""

    return "\n".join(TASK_OPTIONS)


# =========================================================
# AGENT REGISTRY
# =========================================================

AGENTS = {
    "task": task_agent,
    "work": work_agent,
    "support": support_agent,
}


DISPLAY_NAMES = {
    "task": "Rice",
    "work": "Hadi",
    "support": "Roman",
}


# =========================================================
# MEMORY
# =========================================================

conversation_histories: dict[
    tuple[str, str],
    list
] = {}


async def run_with_history(
    agent,
    agent_key,
    conversation_id,
    prompt
):

    key = (
        conversation_id,
        agent_key
    )

    history = conversation_histories.get(key)

    if history:

        result = await agent.run(
            prompt,
            message_history=history
        )

    else:

        result = await agent.run(prompt)

    conversation_histories[key] = (
        result.all_messages()
    )

    return result


# =========================================================
# HEALTH ENDPOINT
# =========================================================

@app.get("/health")
async def health():
    with engine.connect() as conn:
        mysql = conn.execute(text("SELECT 1")).scalar()

    return {
        "status": "ok",
        "mysql": mysql
    }

    return {
        "status": "ok",
        "model": MODEL,
        "manager": "Sam",
        "agents": [
            "Rice",
            "Hadi",
            "Roman"
        ],
        "task_options": TASK_OPTIONS,
    }


# =========================================================
# CHAT ENDPOINT
# =========================================================

@app.post(
    "/chat",
    response_model=ChatResponse
)
async def chat(request: ChatRequest):

    if not os.getenv("OPENAI_API_KEY"):

        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured."
        )

    conversation_id = (
        request.conversation_id
        or str(uuid.uuid4())
    )

    prompt = request.message.strip()

    try:

        # --------------------------
        # SAM ROUTES REQUEST
        # --------------------------

        if request.target == "sam":

            route_result = await run_with_history(
                sam_agent,
                "sam",
                conversation_id,
                prompt
            )

            decision = route_result.output

            worker = AGENTS[
                decision.destination
            ]

            worker_result = await run_with_history(
                worker,
                decision.destination,
                conversation_id,
                prompt
            )

            return ChatResponse(
                reply=str(worker_result.output),

                responding_agent=
                DISPLAY_NAMES[
                    decision.destination
                ],

                conversation_id=
                conversation_id,

                route=RouteMetadata(
                    destination=
                    decision.destination,

                    priority=
                    decision.priority,

                    notify=
                    decision.notify,

                    reason=
                    decision.reason
                )
            )

        # --------------------------
        # DIRECT AGENT REQUEST
        # --------------------------

        worker = AGENTS[
            request.target
        ]

        worker_result = await run_with_history(
            worker,
            request.target,
            conversation_id,
            prompt
        )

        return ChatResponse(
            reply=str(worker_result.output),

            responding_agent=
            DISPLAY_NAMES[
                request.target
            ],

            conversation_id=
            conversation_id,

            route=None
        )

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {exc}"
        ) from exc
