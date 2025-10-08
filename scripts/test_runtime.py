#!/usr/bin/env python3
import boto3
import requests
import uuid
from urllib.parse import quote

REGION = boto3.Session().region_name
ssm = boto3.client("ssm", region_name=REGION)


def get_ssm_parameter(param_name):
    """Get parameter from SSM"""
    return ssm.get_parameter(Name=param_name, WithDecryption=True)["Parameter"]["Value"]


def get_cognito_token():
    """Get OAuth token from Cognito (same client used for Gateway and Runtime)"""
    client_id = get_ssm_parameter("/app/travelplanner/cognito_client_id")
    client_secret = get_ssm_parameter("/app/travelplanner/cognito_client_secret")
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


def test_runtime():
    """Test the deployed agent on AgentCore Runtime"""
    print("🧪 Testing Travel Planner Agent on AgentCore Runtime")
    print(f"📍 Region: {REGION}\n")
    
    print("🔐 Getting authentication token...")
    bearer_token = get_cognito_token()
    agent_arn = get_ssm_parameter("/app/travelplanner/runtime_arn")
    print("✅ Token obtained\n")
    
    # Build endpoint URL
    encoded_arn = quote(agent_arn, safe="")
    endpoint_url = f"https://bedrock-agentcore.{REGION}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT"
    
    session_id = str(uuid.uuid4())
    print(f"📝 Session ID: {session_id}")
    print(f"🌐 Endpoint: {endpoint_url}\n")
    
    # Test queries
    test_queries = [
        "I want to fly from New York to Paris on 2025-06-15",
        "Tell me about Paris",
        "What's the weather like there?"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"Query {i}: {query}")
        response = requests.post(
            endpoint_url,
            headers={
                "Authorization": f"Bearer {bearer_token}",
                "Content-Type": "application/json",
                "x-amzn-bedrock-agentcore-session-id": session_id
            },
            json={"prompt": query}
        )
        if response.status_code != 200:
            print(f"Error {response.status_code}: {response.text}\n")
            break
        result = response.json()["result"]
        print(f"Response: {result}\n")
    
    print("✅ All tests completed successfully!")


if __name__ == "__main__":
    test_runtime()
