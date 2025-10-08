# Travel Planner Web Chat Interface

A simple HTML/CSS/JavaScript web interface for the Travel Planner AI Agent deployed on Amazon Bedrock AgentCore Runtime.

## Features

- **Clean Chat Interface** - Modern, responsive design
- **Session Management** - Persistent conversations with memory
- **Response Timing** - Performance metrics for each response
- **Typing Indicators** - Visual feedback while agent is thinking
- **Secure Authentication** - Cognito tokens managed server-side
- **Welcome Message** - Helpful introduction to agent capabilities

## Prerequisites

- Deployed AgentCore Runtime agent (from deploy_runtime.py)
- Python 3.10+ with Flask installed

## Installation

```bash
pip install flask
```

## Running the Application

```bash
cd web
python server.py
```

Then open your browser to: http://localhost:8080

## How It Works

1. **Frontend** (index.html, style.css, app.js): Provides the chat UI
2. **Backend** (server.py): Flask server that:
   - Serves the static files
   - Authenticates with Cognito
   - Proxies requests to AgentCore Runtime
   - Manages session IDs

## Architecture

```
Browser → Flask Server → Cognito (Auth) → AgentCore Runtime → Agent
```

The Flask server handles authentication and proxying to keep credentials secure on the server side.
