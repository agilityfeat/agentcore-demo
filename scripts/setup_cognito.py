#!/usr/bin/env python3
import boto3
import sys

REGION = boto3.Session().region_name
cognito = boto3.client("cognito-idp", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)

USER_POOL_NAME = "TravelPlannerUserPool"
CLIENT_NAME = "TravelPlannerClient"


def create_cognito_resources():
    """Create Cognito User Pool and Client"""
    print("🚀 Creating Cognito resources")
    
    try:
        # Create User Pool
        pool_response = cognito.create_user_pool(
            PoolName=USER_POOL_NAME,
            Policies={"PasswordPolicy": {"MinimumLength": 8}},
            AutoVerifiedAttributes=["email"]
        )
        user_pool_id = pool_response["UserPool"]["Id"]
        print(f"✅ Created User Pool: {user_pool_id}")
        
        # Get discovery URL
        account_id = boto3.client("sts").get_caller_identity()["Account"]
        discovery_url = f"https://cognito-idp.{REGION}.amazonaws.com/{user_pool_id}/.well-known/openid-configuration"
        
        # Create Resource Server
        cognito.create_resource_server(
            UserPoolId=user_pool_id,
            Identifier="travel-api",
            Name="TravelAPI",
            Scopes=[{"ScopeName": "tools.access", "ScopeDescription": "Access to travel tools"}]
        )
        print("✅ Created Resource Server")
        
        # Create App Client
        client_response = cognito.create_user_pool_client(
            UserPoolId=user_pool_id,
            ClientName=CLIENT_NAME,
            GenerateSecret=True,
            AllowedOAuthFlows=["client_credentials"],
            AllowedOAuthScopes=["travel-api/tools.access"],
            AllowedOAuthFlowsUserPoolClient=True
        )
        client_id = client_response["UserPoolClient"]["ClientId"]
        client_secret = client_response["UserPoolClient"]["ClientSecret"]
        print(f"✅ Created App Client: {client_id}")
        
        # Create User Pool Domain
        domain_name = f"travel-planner-{account_id}"
        try:
            cognito.create_user_pool_domain(
                Domain=domain_name,
                UserPoolId=user_pool_id
            )
            print(f"✅ Created Domain: {domain_name}")
        except cognito.exceptions.InvalidParameterException:
            print(f"📋 Domain already exists: {domain_name}")
        
        # Store in SSM
        token_url = f"https://{domain_name}.auth.{REGION}.amazoncognito.com/oauth2/token"
        
        ssm.put_parameter(Name="/app/travelplanner/cognito_user_pool_id", Value=user_pool_id, Type="String", Overwrite=True)
        ssm.put_parameter(Name="/app/travelplanner/cognito_client_id", Value=client_id, Type="String", Overwrite=True)
        ssm.put_parameter(Name="/app/travelplanner/cognito_client_secret", Value=client_secret, Type="SecureString", Overwrite=True)
        ssm.put_parameter(Name="/app/travelplanner/cognito_discovery_url", Value=discovery_url, Type="String", Overwrite=True)
        ssm.put_parameter(Name="/app/travelplanner/cognito_token_url", Value=token_url, Type="String", Overwrite=True)
        ssm.put_parameter(Name="/app/travelplanner/cognito_scope", Value="travel-api/tools.access", Type="String", Overwrite=True)
        
        print("🎉 Cognito setup completed!")
        
    except cognito.exceptions.UsernameExistsException:
        print("📋 Cognito resources already exist")
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    create_cognito_resources()
