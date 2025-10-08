from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient
from mcp.client.streamable_http import streamablehttp_client
from travel_memory import get_memory_hooks
import boto3
import requests

MODEL_ID = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"
REGION = boto3.Session().region_name

SYSTEM_PROMPT = """You are a helpful travel planning assistant.
Your role is to help users plan their trips by:
- Searching for available flights
- Providing destination information
- Remembering user preferences and past conversations
- Offering personalized travel recommendations

Use the available tools to provide accurate information."""


def get_ssm_parameter(param_name: str, secure: bool = False) -> str:
    ssm = boto3.client("ssm", region_name=REGION)
    return ssm.get_parameter(Name=param_name, WithDecryption=secure)["Parameter"]["Value"]


def get_cognito_token() -> str:
    """Get OAuth token from Cognito"""
    client_id = get_ssm_parameter("/app/travelplanner/cognito_client_id")
    client_secret = get_ssm_parameter("/app/travelplanner/cognito_client_secret", secure=True)
    token_url = get_ssm_parameter("/app/travelplanner/cognito_token_url")
    scope = get_ssm_parameter("/app/travelplanner/cognito_scope")
    
    response = requests.post(
        token_url,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": scope
        }
    )
    response.raise_for_status()
    return response.json()["access_token"]


# Get Gateway URL and token
gateway_url = get_ssm_parameter("/app/travelplanner/gateway_url")
access_token = get_cognito_token()

# Set up MCP client with authentication
mcp_client = MCPClient(
    lambda: streamablehttp_client(
        gateway_url,
        headers={"Authorization": f"Bearer {access_token}"}
    )
)

# Create the agent with memory hooks and MCP tools
model = BedrockModel(model_id=MODEL_ID)
memory_hooks = get_memory_hooks()

# Start MCP client and get tools
mcp_client.start()
tools = mcp_client.list_tools_sync()

agent = Agent(
    model=model,
    tools=tools,
    system_prompt=SYSTEM_PROMPT,
    hooks=[memory_hooks]
)

# Initialize AgentCore Runtime App
app = BedrockAgentCoreApp()


@app.entrypoint
def invoke(payload):
    """AgentCore Runtime entrypoint function"""
    user_input = payload.get("prompt", "")
    response = agent(user_input)
    return {"result": response.message}


if __name__ == "__main__":
    app.run()
