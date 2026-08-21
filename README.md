# Sam Agent — Xcode Version

This project contains:

- A native **SwiftUI iOS/iPadOS app**
- **Sam**, the manager/router
- **Daily Task Score Calculator**
- **Work Agent**
- **Support Friend**
- A small **FastAPI + Pydantic AI + OpenAI** backend

## Architecture

```text
iPhone / iPad / Simulator
        |
        | HTTP (development)
        v
FastAPI + Pydantic AI backend on Mac
        |
       Sam
    /   |    \
 Task  Work  Support
        |
        v
    OpenAI API
```

The OpenAI API key is kept in the backend and is never embedded in the iOS app.

---

## First-time backend setup

Open `backend/setup_backend.command`.

macOS may ask for permission to open it. If Finder blocks it, right-click the file and choose **Open**.

The script:
1. Creates `backend/.venv` only if it does not already exist.
2. Installs the Python packages.
3. Creates `.env` from `.env.example`.
4. Opens `.env` so you can add your API key.

Your `.env` should contain:

```text
OPENAI_API_KEY="your_real_key_here"
OPENAI_MODEL="openai:gpt-5.6-terra"
```

Save the file.

## Starting Sam after setup

Double-click:

`backend/start_backend.command`

Leave that Terminal window open while using the Xcode app.

Health check:

`http://127.0.0.1:8000/health`

---

## Open the iOS app

Double-click:

`SamAgentApp.xcodeproj`

In Xcode:

1. Select the **SamAgentApp** target.
2. Under **Signing & Capabilities**, select your Apple development team if Xcode asks.
3. Choose an iPhone Simulator.
4. Press **Run**.

For the simulator, the default backend address is:

`http://127.0.0.1:8000`

---

## Running on a physical iPhone

The backend runs on your Mac, so the app needs your Mac's local network IP.

On the Mac:

```bash
ipconfig getifaddr en0
```

If it prints, for example:

```text
192.168.1.20
```

Open the gear icon in the Sam app and set:

```text
http://192.168.1.20:8000
```

The Mac and iPhone must be on the same local network.

---

## Current Sam behavior

Sam routes:

- Daily task scoring/progress -> Task Agent
- Work-related queries/models -> Work Agent
- Casual/reflection/support -> Support Friend

The real priority and notification algorithm is intentionally **not** implemented yet.

Until you define it:

```text
priority = normal
notify = false
```

## Current memory

Conversation history is stored in RAM in the Python backend.

Restarting the backend clears it.

The next persistence upgrade should be SQLite.

## Development security note

`Info.plist` currently allows local HTTP traffic so the app can talk to the Mac during development.

For a production/App Store build:
- deploy the backend behind HTTPS,
- remove the broad HTTP exception,
- add authentication to your backend.
