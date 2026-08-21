# Sam Multi-Agent App

A small Streamlit + Pydantic AI + OpenAI application with:

- **Sam** — manager/router
- **Daily Task Score Calculator**
- **Work Agent**
- **Support Friend**

Sam currently routes messages. The user's final priority and notification rules
are intentionally left as a later policy layer.

## 1. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 2. Install packages

```bash
python -m pip install -r requirements.txt
```

## 3. Add your API key

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Then edit `.env` and replace `your_key_here` with your OpenAI API key.

Do not put the key directly in `app.py`, and do not commit `.env` to GitHub.

## 4. Run

```bash
streamlit run app.py
```

## Current architecture

```text
                   You
                    |
         +----------+----------+
         |                     |
     talk to Sam          talk directly
         |                     |
        Sam               any subagent
         |
   structured route
    /      |      \
 Task     Work    Support
 Agent    Agent    Friend
```

## Where to add the next rules

- Sam's priority/notification rules:
  edit `SAM_INSTRUCTIONS`
- Task scoring formula:
  edit `TASK_AGENT_INSTRUCTIONS` or move it into a Pydantic model/function
- Promotion criteria:
  add a structured promotion state later
- Persistence:
  replace Streamlit session memory with SQLite
