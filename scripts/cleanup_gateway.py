#!/usr/bin/env python3
import boto3
import sys
import time

REGION = boto3.Session().region_name
iam = boto3.client("iam", region_name=REGION)
lambda_client = boto3.client("lambda", region_name=REGION)
gateway_client = boto3.client("bedrock-agentcore-control", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)


def delete_gateway():
    """Delete Gateway and its targets"""
    gateway_id = None
    try:
        gateway_id = ssm.get_parameter(Name="/app/travelplanner/gateway_id")["Parameter"]["Value"]
        
        # Delete all gateway targets first
        print(f"🔍 Listing targets for gateway: {gateway_id}")
        targets_response = gateway_client.list_gateway_targets(gatewayIdentifier=gateway_id)
        targets = targets_response.get("items", [])
        
        if targets:
            for target in targets:
                target_id = target["targetId"]
                print(f"🗑️  Deleting target: {target_id}")
                gateway_client.delete_gateway_target(
                    gatewayIdentifier=gateway_id,
                    targetId=target_id
                )
                print(f"✅ Deleted Gateway target: {target_id}")
            
            # Wait for targets to be deleted
            print("⏳ Waiting for targets to be deleted...")
            time.sleep(5)
        else:
            print("ℹ️  No targets found")
        
        # Delete gateway
        gateway_client.delete_gateway(gatewayIdentifier=gateway_id)
        print(f"✅ Deleted Gateway: {gateway_id}")
        
        # Delete SSM parameters
        ssm.delete_parameter(Name="/app/travelplanner/gateway_id")
        ssm.delete_parameter(Name="/app/travelplanner/gateway_url")
    except ssm.exceptions.ParameterNotFound:
        print("⚠️  Gateway ID not found in SSM")
    except Exception as e:
        print(f"⚠️  Gateway cleanup: {str(e)}")
        if gateway_id:
            print(f"💡 Try manually: aws bedrock-agentcore-control list-gateway-targets --gateway-identifier {gateway_id}")


def delete_lambda():
    """Delete Lambda function"""
    try:
        lambda_arn = ssm.get_parameter(Name="/app/travelplanner/lambda_arn")["Parameter"]["Value"]
        lambda_client.delete_function(FunctionName="travelplanner-tools")
        print("✅ Deleted Lambda function")
        ssm.delete_parameter(Name="/app/travelplanner/lambda_arn")
    except Exception as e:
        print(f"⚠️  Lambda cleanup: {str(e)}")


def delete_roles():
    """Delete IAM roles"""
    roles = ["TravelPlannerLambdaRole", "TravelPlannerGatewayRole"]
    
    for role_name in roles:
        try:
            # Detach managed policies
            policies = iam.list_attached_role_policies(RoleName=role_name)
            for policy in policies["AttachedPolicies"]:
                iam.detach_role_policy(RoleName=role_name, PolicyArn=policy["PolicyArn"])
            
            # Delete inline policies
            inline_policies = iam.list_role_policies(RoleName=role_name)
            for policy_name in inline_policies["PolicyNames"]:
                iam.delete_role_policy(RoleName=role_name, PolicyName=policy_name)
            
            # Delete role
            iam.delete_role(RoleName=role_name)
            print(f"✅ Deleted role: {role_name}")
        except Exception as e:
            print(f"⚠️  Role cleanup ({role_name}): {str(e)}")


def cleanup_gateway():
    """Main cleanup function"""
    print("🗑️  Cleaning up AgentCore Gateway resources")
    
    delete_gateway()
    delete_lambda()
    delete_roles()
    
    print("🎉 Gateway cleanup completed!")


if __name__ == "__main__":
    cleanup_gateway()
