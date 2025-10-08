# Travel Planner AI Agent

A simple travel planning agent built with Amazon Bedrock AgentCore and Strands Agents SDK.

## Features

- **Search Flights**: Find available flights between cities with pricing and schedules
- **Destination Info**: Get comprehensive destination guides with attractions, weather, and travel tips

## Prerequisites

- AWS account with credentials configured
- Python 3.10+
- Docker or Finch (for local testing)
- Model Access: Anthropic Claude 3.7 enabled in Amazon Bedrock
- AWS Permissions: `BedrockAgentCoreFullAccess` and `AmazonBedrockFullAccess`

## Installation

```bash
pip install -r requirements.txt
```

## Local Testing

```bash
# Start the agent
python travel_planner_agent.py

# Test in another terminal
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"prompt": "I want to fly from New York to Paris on 2025-06-15"}'

# Get destination info
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Tell me about Tokyo"}'
```

## Deploy to AWS

```bash
# Configure and deploy
agentcore configure -e travel_planner_agent.py
agentcore launch

# Test deployed agent
agentcore invoke '{"prompt": "Find flights from London to Tokyo on 2025-07-20"}'
```

## Example Queries

- "I want to fly from New York to Paris on 2025-06-15"
- "Tell me about Tokyo"
- "What are the top attractions in Sydney?"
- "Find me flights from Los Angeles to Sydney next month"
- "I'm planning a trip to London, what should I know?"

## Supported Destinations

- New York ↔ Paris
- London ↔ Tokyo
- Los Angeles ↔ Sydney

Additional destinations available for information: Paris, Tokyo, Sydney, London, New York
