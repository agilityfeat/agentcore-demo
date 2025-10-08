#!/usr/bin/env python3
import boto3

REGION = boto3.Session().region_name
cognito = boto3.client("cognito-idp", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)


def cleanup_cognito():
    """Delete Cognito resources"""
    import time
    
    try:
        user_pool_id = ssm.get_parameter(Name="/app/travelplanner/cognito_user_pool_id")["Parameter"]["Value"]
        
        # Delete domain first
        account_id = boto3.client("sts").get_caller_identity()["Account"]
        domain_name = f"travel-planner-{account_id}"
        try:
            cognito.delete_user_pool_domain(Domain=domain_name, UserPoolId=user_pool_id)
            print(f"✅ Deleted domain: {domain_name}")
            # Wait for domain deletion to complete
            time.sleep(5)
        except Exception:
            pass
        
        # Delete user pool (deletes clients and resource servers)
        cognito.delete_user_pool(UserPoolId=user_pool_id)
        print(f"✅ Deleted User Pool: {user_pool_id}")
        
        # Delete SSM parameters
        params = [
            "/app/travelplanner/cognito_user_pool_id",
            "/app/travelplanner/cognito_client_id",
            "/app/travelplanner/cognito_client_secret",
            "/app/travelplanner/cognito_discovery_url",
            "/app/travelplanner/cognito_token_url",
            "/app/travelplanner/cognito_scope"
        ]
        for param in params:
            try:
                ssm.delete_parameter(Name=param)
            except:
                pass
        print("🧹 Deleted SSM parameters")
        print("🎉 Cognito cleanup completed!")
        
    except Exception as e:
        print(f"⚠️  Cognito cleanup: {str(e)}")


if __name__ == "__main__":
    cleanup_cognito()
