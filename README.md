# Travel Planner AI Agent

A simple travel planning agent built with Amazon Bedrock AgentCore and Strands Agents SDK.

## Features

- **Search Flights**: Find available flights between cities with pricing and schedules
- **Destination Info**: Get comprehensive destination guides with attractions, weather, and travel tips
- **Short-Term Memory**: Maintains conversation context within sessions
- **Long-Term Memory**: Remembers user preferences and travel history across sessions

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

## Setup Memory Resources

Before running the agent, create the required AgentCore Memory resources:

```bash
python scripts/setup_memory.py
```

This creates:
- AgentCore Memory resource with USER_PREFERENCE and SEMANTIC strategies
- SSM parameter to store memory ID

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

## Cleanup

To delete all created resources:

```bash
python scripts/cleanup_memory.py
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

## Memory Capabilities

The agent uses Amazon Bedrock AgentCore Memory to:
- **Short-Term Memory**: Remember conversation context within the current session
- **Long-Term Memory**: 
  - USER_PREFERENCE strategy: Learn traveler preferences (budget, travel style, destinations)
  - SEMANTIC strategy: Store factual information from conversations
