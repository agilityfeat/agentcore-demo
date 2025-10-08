#!/usr/bin/env python3
import boto3
import json
import sys
import time

REGION = boto3.Session().region_name
iam = boto3.client("iam", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)


def get_ssm_parameter(param_name):
    """Get parameter from SSM"""
    try:
        return ssm.get_parameter(Name=param_name)["Parameter"]["Value"]
    except:
        return None


def create_runtime_execution_role():
    """Create IAM role for AgentCore Runtime"""
    role_name = "TravelPlannerRuntimeRole"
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
        "Statement": [
            {
                "Sid": "ECRImageAccess",
                "Effect": "Allow",
                "Action": ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"],
                "Resource": f"arn:aws:ecr:{REGION}:{account_id}:repository/*"
            },
            {
                "Sid": "ECRTokenAccess",
                "Effect": "Allow",
                "Action": ["ecr:GetAuthorizationToken"],
                "Resource": "*"
            },
            {
                "Effect": "Allow",
                "Action": ["logs:DescribeLogStreams", "logs:CreateLogGroup"],
                "Resource": f"arn:aws:logs:{REGION}:{account_id}:log-group:/aws/bedrock-agentcore/runtimes/*"
            },
            {
                "Effect": "Allow",
                "Action": ["logs:DescribeLogGroups"],
                "Resource": f"arn:aws:logs:{REGION}:{account_id}:log-group:*"
            },
            {
                "Effect": "Allow",
                "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
                "Resource": f"arn:aws:logs:{REGION}:{account_id}:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*"
            },
            {
                "Effect": "Allow",
                "Action": [
                    "xray:PutTraceSegments",
                    "xray:PutTelemetryRecords",
                    "xray:GetSamplingRules",
                    "xray:GetSamplingTargets"
                ],
                "Resource": "*"
            },
            {
                "Effect": "Allow",
                "Resource": "*",
                "Action": "cloudwatch:PutMetricData",
                "Condition": {
                    "StringEquals": {"cloudwatch:namespace": "bedrock-agentcore"}
                }
            },
            {
                "Sid": "GetAgentAccessToken",
                "Effect": "Allow",
                "Action": [
                    "bedrock-agentcore:GetWorkloadAccessToken",
                    "bedrock-agentcore:GetWorkloadAccessTokenForJWT",
                    "bedrock-agentcore:GetWorkloadAccessTokenForUserId"
                ],
                "Resource": [
                    f"arn:aws:bedrock-agentcore:{REGION}:{account_id}:workload-identity-directory/default",
                    f"arn:aws:bedrock-agentcore:{REGION}:{account_id}:workload-identity-directory/default/workload-identity/travel_planner_agent-*"
                ]
            },
            {
                "Sid": "BedrockModelInvocation",
                "Effect": "Allow",
                "Action": [
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                    "bedrock:ApplyGuardrail",
                    "bedrock:Retrieve"
                ],
                "Resource": [
                    f"arn:aws:bedrock:*::foundation-model/*",
                    f"arn:aws:bedrock:*:{account_id}:inference-profile/*"
                ]
            },
            {
                "Sid": "GatewayAccess",
                "Effect": "Allow",
                "Action": ["bedrock-agentcore:InvokeGateway"],
                "Resource": f"arn:aws:bedrock-agentcore:{REGION}:{account_id}:gateway/*"
            },
            {
                "Sid": "MemoryAccess",
                "Effect": "Allow",
                "Action": ["bedrock-agentcore:*"],
                "Resource": f"arn:aws:bedrock-agentcore:{REGION}:{account_id}:memory/*"
            },
            {
                "Sid": "SSMParameterAccess",
                "Effect": "Allow",
                "Action": ["ssm:GetParameter"],
                "Resource": f"arn:aws:ssm:{REGION}:{account_id}:parameter/app/travelplanner/*"
            }
        ]
    }
    
    try:
        role = iam.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="Role for travel planner AgentCore Runtime"
        )
        role_arn = role["Role"]["Arn"]
        
        iam.put_role_policy(
            RoleName=role_name,
            PolicyName="RuntimeExecutionPolicy",
            PolicyDocument=json.dumps(policy_document)
        )
        print(f"✅ Created Runtime role: {role_arn}")
        return role_arn
    except iam.exceptions.EntityAlreadyExistsException:
        role = iam.get_role(RoleName=role_name)
        print(f"📋 Using existing Runtime role: {role['Role']['Arn']}")
        return role["Role"]["Arn"]


def deploy_runtime():
    """Deploy agent to AgentCore Runtime"""
    from bedrock_agentcore_starter_toolkit import Runtime
    
    print("🚀 Deploying Travel Planner to AgentCore Runtime")
    print(f"📍 Region: {REGION}")
    
    # Check prerequisites
    memory_id = get_ssm_parameter("/app/travelplanner/agentcore/memory_id")
    if not memory_id:
        print("❌ Memory not configured. Run setup_memory.py first")
        sys.exit(1)
    
    client_id = get_ssm_parameter("/app/travelplanner/cognito_client_id")
    discovery_url = get_ssm_parameter("/app/travelplanner/cognito_discovery_url")
    if not client_id or not discovery_url:
        print("❌ Cognito not configured. Run setup_cognito.py first")
        sys.exit(1)
    
    # Create execution role
    execution_role_arn = create_runtime_execution_role()
    
    # Wait for IAM propagation
    print("⏳ Waiting for IAM role to propagate...")
    time.sleep(10)
    
    # Initialize Runtime
    agentcore_runtime = Runtime()
    
    # Configure deployment
    print("📝 Configuring deployment...")
    agentcore_runtime.configure(
        entrypoint="travel_planner_agent_gateway.py",
        execution_role=execution_role_arn,
        auto_create_ecr=True,
        requirements_file="requirements.txt",
        region=REGION,
        agent_name="travel_planner_agent",
        authorizer_configuration={
            "customJWTAuthorizer": {
                "allowedClients": [client_id],
                "discoveryUrl": discovery_url
            }
        }
    )
    print("✅ Configuration completed")
    
    # Launch deployment
    print("🚀 Launching deployment (this may take several minutes)...")
    launch_result = agentcore_runtime.launch()
    agent_arn = launch_result.agent_arn
    print(f"✅ Launch initiated: {agent_arn}")
    
    # Store agent ARN
    ssm.put_parameter(
        Name="/app/travelplanner/runtime_arn",
        Value=agent_arn,
        Type="String",
        Overwrite=True
    )
    
    # Wait for deployment
    print("⏳ Waiting for deployment to complete...")
    status_response = agentcore_runtime.status()
    status = status_response.endpoint["status"]
    
    end_status = ["READY", "CREATE_FAILED", "DELETE_FAILED", "UPDATE_FAILED"]
    while status not in end_status:
        print(f"   Status: {status}")
        time.sleep(30)
        status_response = agentcore_runtime.status()
        status = status_response.endpoint["status"]
    
    if status == "READY":
        print("🎉 Deployment completed successfully!")
        print(f"   Agent ARN: {agent_arn}")
        print(f"   Status: {status}")
        print("\n💡 Test with: python scripts/test_runtime.py")
    else:
        print(f"❌ Deployment failed with status: {status}")
        sys.exit(1)


if __name__ == "__main__":
    deploy_runtime()
