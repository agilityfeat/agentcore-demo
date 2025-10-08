#!/usr/bin/env python3
import boto3
import json
import sys
import zipfile
import os
from pathlib import Path

REGION = boto3.Session().region_name
iam = boto3.client("iam", region_name=REGION)
lambda_client = boto3.client("lambda", region_name=REGION)
gateway_client = boto3.client("bedrock-agentcore-control", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)

GATEWAY_NAME = "travelplanner-gw"
LAMBDA_NAME = "travelplanner-tools"


def create_lambda_zip():
    """Create Lambda deployment package"""
    zip_path = "lambda_function.zip"
    with zipfile.ZipFile(zip_path, "w") as zipf:
        zipf.write("lambda/lambda_function.py", "lambda_function.py")
    return zip_path


def create_lambda_role():
    """Create IAM role for Lambda"""
    role_name = "TravelPlannerLambdaRole"
    
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "lambda.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }
    
    try:
        role = iam.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="Role for travel planner Lambda function"
        )
        role_arn = role["Role"]["Arn"]
        
        iam.attach_role_policy(
            RoleName=role_name,
            PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
        )
        print(f"✅ Created Lambda role: {role_arn}")
        return role_arn
    except iam.exceptions.EntityAlreadyExistsException:
        role = iam.get_role(RoleName=role_name)
        print(f"📋 Using existing Lambda role: {role['Role']['Arn']}")
        return role["Role"]["Arn"]


def create_gateway_role():
    """Create IAM role for Gateway"""
    role_name = "TravelPlannerGatewayRole"
    account_id = boto3.client("sts").get_caller_identity()["Account"]
    
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "bedrock-agentcore.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }
    
    policy_document = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Action": "lambda:InvokeFunction",
            "Resource": f"arn:aws:lambda:{REGION}:{account_id}:function:{LAMBDA_NAME}"
        }]
    }
    
    try:
        role = iam.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="Role for travel planner Gateway"
        )
        role_arn = role["Role"]["Arn"]
        
        iam.put_role_policy(
            RoleName=role_name,
            PolicyName="LambdaInvokePolicy",
            PolicyDocument=json.dumps(policy_document)
        )
        print(f"✅ Created Gateway role: {role_arn}")
        return role_arn
    except iam.exceptions.EntityAlreadyExistsException:
        role = iam.get_role(RoleName=role_name)
        print(f"📋 Using existing Gateway role: {role['Role']['Arn']}")
        return role["Role"]["Arn"]


def create_lambda_function(role_arn):
    """Create Lambda function"""
    zip_path = create_lambda_zip()
    
    try:
        with open(zip_path, "rb") as f:
            response = lambda_client.create_function(
                FunctionName=LAMBDA_NAME,
                Runtime="python3.12",
                Role=role_arn,
                Handler="lambda_function.lambda_handler",
                Code={"ZipFile": f.read()},
                Timeout=30,
                MemorySize=256
            )
        lambda_arn = response["FunctionArn"]
        print(f"✅ Created Lambda function: {lambda_arn}")
        os.remove(zip_path)
        return lambda_arn
    except lambda_client.exceptions.ResourceConflictException:
        response = lambda_client.get_function(FunctionName=LAMBDA_NAME)
        lambda_arn = response["Configuration"]["FunctionArn"]
        print(f"📋 Using existing Lambda: {lambda_arn}")
        os.remove(zip_path)
        return lambda_arn


def create_gateway(gateway_role_arn):
    """Create AgentCore Gateway with authentication"""
    # Check if gateway already exists
    try:
        gateway_id = ssm.get_parameter(Name="/app/travelplanner/gateway_id")["Parameter"]["Value"]
        gateway = gateway_client.get_gateway(gatewayIdentifier=gateway_id)
        print(f"📋 Using existing Gateway: {gateway_id}")
        return gateway_id, gateway["gatewayUrl"]
    except (ssm.exceptions.ParameterNotFound, gateway_client.exceptions.ResourceNotFoundException):
        pass
    
    try:
        # Get Cognito config from SSM
        client_id = ssm.get_parameter(Name="/app/travelplanner/cognito_client_id")["Parameter"]["Value"]
        discovery_url = ssm.get_parameter(Name="/app/travelplanner/cognito_discovery_url")["Parameter"]["Value"]
        
        auth_config = {
            "customJWTAuthorizer": {
                "allowedClients": [client_id],
                "discoveryUrl": discovery_url
            }
        }
        
        response = gateway_client.create_gateway(
            name=GATEWAY_NAME,
            roleArn=gateway_role_arn,
            protocolType="MCP",
            authorizerType="CUSTOM_JWT",
            authorizerConfiguration=auth_config,
            description="Travel Planner AgentCore Gateway"
        )
        gateway_id = response["gatewayId"]
        gateway_url = response["gatewayUrl"]
        print(f"✅ Created Gateway: {gateway_id}")
        print(f"   URL: {gateway_url}")
        return gateway_id, gateway_url
    except ssm.exceptions.ParameterNotFound:
        print("❌ Cognito not configured. Run setup_cognito.py first")
        sys.exit(1)
    except gateway_client.exceptions.ConflictException:
        print("📋 Gateway already exists, retrieving...")
        gateways = gateway_client.list_gateways()
        for gw in gateways.get("gateways", []):
            if gw["name"] == GATEWAY_NAME:
                gateway_id = gw["gatewayId"]
                gw_details = gateway_client.get_gateway(gatewayIdentifier=gateway_id)
                return gateway_id, gw_details["gatewayUrl"]
        raise


def create_gateway_target(gateway_id, lambda_arn):
    """Create Gateway target"""
    import time
    
    # Wait for gateway to be ACTIVE
    print("⏳ Waiting for Gateway to be ACTIVE...")
    max_wait = 120
    waited = 0
    while waited < max_wait:
        try:
            gateway = gateway_client.get_gateway(gatewayIdentifier=gateway_id)
            if gateway["status"] == "ACTIVE":
                break
            time.sleep(5)
            waited += 5
        except:
            time.sleep(5)
            waited += 5
    
    with open("lambda/api_spec.json", "r") as f:
        api_spec = json.load(f)
    
    target_config = {
        "mcp": {
            "lambda": {
                "lambdaArn": lambda_arn,
                "toolSchema": {"inlinePayload": api_spec}
            }
        }
    }
    
    credential_config = [{"credentialProviderType": "GATEWAY_IAM_ROLE"}]
    
    try:
        response = gateway_client.create_gateway_target(
            gatewayIdentifier=gateway_id,
            name="TravelTools",
            description="Travel planner tools",
            targetConfiguration=target_config,
            credentialProviderConfigurations=credential_config
        )
        print(f"✅ Created Gateway target: {response['targetId']}")
    except Exception as e:
        if "already exists" in str(e).lower() or "conflict" in str(e).lower():
            print("📋 Gateway target already exists")
        else:
            print(f"⚠️  Gateway target error: {str(e)}")
            print("💡 Run: python scripts/add_gateway_target.py to retry")


def setup_gateway():
    """Main setup function"""
    print("🚀 Setting up AgentCore Gateway for Travel Planner")
    print(f"📍 Region: {REGION}")
    
    # Create roles
    lambda_role_arn = create_lambda_role()
    gateway_role_arn = create_gateway_role()
    
    # Wait for IAM propagation
    import time
    print("⏳ Waiting for IAM roles to propagate...")
    time.sleep(10)
    
    # Create Lambda
    lambda_arn = create_lambda_function(lambda_role_arn)
    
    # Create Gateway
    gateway_id, gateway_url = create_gateway(gateway_role_arn)
    
    # Create Gateway target
    create_gateway_target(gateway_id, lambda_arn)
    
    # Store in SSM
    ssm.put_parameter(Name="/app/travelplanner/gateway_id", Value=gateway_id, Type="String", Overwrite=True)
    ssm.put_parameter(Name="/app/travelplanner/gateway_url", Value=gateway_url, Type="String", Overwrite=True)
    ssm.put_parameter(Name="/app/travelplanner/lambda_arn", Value=lambda_arn, Type="String", Overwrite=True)
    
    print("🎉 Gateway setup completed successfully!")
    print(f"   Gateway ID: {gateway_id}")
    print(f"   Gateway URL: {gateway_url}")


if __name__ == "__main__":
    setup_gateway()
