# Travel Planner AI Agent

A simple travel planning agent built with Amazon Bedrock AgentCore and Strands Agents SDK.

## Features

- **Search Flights**: Find available flights between cities with pricing and schedules
- **Destination Info**: Get comprehensive destination guides with attractions, weather, and travel tips
- **Short-Term Memory**: Maintains conversation context within sessions
- **Long-Term Memory**: Remembers user preferences and travel history across sessions
- **AgentCore Gateway**: Centralized MCP-compatible tools via Lambda functions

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

## Setup Resources

### Option 1: Local Tools (Simple)

Setup memory only:

```bash
python scripts/setup_memory.py
```

### Option 2: Gateway Tools (Production-Ready)

Setup memory, authentication, and gateway:

```bash
python scripts/setup_memory.py
python scripts/setup_cognito.py
python scripts/setup_gateway.py
```

This creates:
- AgentCore Memory resource with USER_PREFERENCE and SEMANTIC strategies
- Cognito User Pool and Client for OAuth authentication
- Lambda function with travel tools
- AgentCore Gateway with MCP endpoint and JWT authentication
- IAM roles for Lambda and Gateway
- SSM parameters for configuration

## Local Testing

### With Local Tools:

```bash
python travel_planner_agent.py
```

### With Gateway Tools:

```bash
python travel_planner_agent_gateway.py
```

### Test the agent:

```bash
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"prompt": "I want to fly from New York to Paris on 2025-06-15"}'
```

## Deploy to AWS

### Deploy to AgentCore Runtime:

```bash
python scripts/deploy_runtime.py
```

This will:
- Create IAM execution role for Runtime
- Configure agent with Cognito authentication
- Build and deploy Docker container
- Wait for deployment to be READY

### Test Deployed Agent:

```bash
python scripts/test_runtime.py
```

## Cleanup

To delete all created resources:

```bash
# If deployed to Runtime
agentcore destroy

# Cleanup other resources
python scripts/cleanup_gateway.py  # If using gateway
python scripts/cleanup_cognito.py  # If using authentication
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
