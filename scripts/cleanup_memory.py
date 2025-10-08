#!/usr/bin/env python3
import boto3
import sys
from bedrock_agentcore.memory import MemoryClient

REGION = boto3.Session().region_name
ssm = boto3.client("ssm", region_name=REGION)
memory_client = MemoryClient(region_name=REGION)

SSM_PARAM = "/app/travelplanner/agentcore/memory_id"


def cleanup_memory():
    """Delete AgentCore memory resource and SSM parameter"""
    try:
        memory_id = ssm.get_parameter(Name=SSM_PARAM)["Parameter"]["Value"]
        print(f"🗑️  Deleting memory: {memory_id}")
        
        memory_client.delete_memory(memory_id=memory_id)
        print(f"✅ Memory deleted: {memory_id}")
        
        ssm.delete_parameter(Name=SSM_PARAM)
        print(f"🧹 Deleted SSM parameter: {SSM_PARAM}")
        print("🎉 Cleanup completed successfully!")
        
    except ssm.exceptions.ParameterNotFound:
        print("⚠️  No memory found to delete")
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    cleanup_memory()
