#!/usr/bin/env python3
import boto3
import sys
from bedrock_agentcore.memory import MemoryClient
from bedrock_agentcore.memory.constants import StrategyType

REGION = boto3.Session().region_name
ssm = boto3.client("ssm", region_name=REGION)
memory_client = MemoryClient(region_name=REGION)

SSM_PARAM = "/app/travelplanner/agentcore/memory_id"
MEMORY_NAME = "TravelPlannerMemory"


def create_memory():
    """Create AgentCore memory resource for travel planner"""
    print(f"🚀 Creating AgentCore memory: {MEMORY_NAME}")
    print(f"📍 Region: {REGION}")

    strategies = [
        {
            StrategyType.USER_PREFERENCE.value: {
                "name": "TravelerPreferences",
                "description": "Captures traveler preferences and behavior",
                "namespaces": ["travel/user/{actorId}/preferences"],
            }
        },
        {
            StrategyType.SEMANTIC.value: {
                "name": "TravelSemantic",
                "description": "Stores facts from travel conversations",
                "namespaces": ["travel/user/{actorId}/semantic"],
            }
        },
    ]

    try:
        print("🔄 Creating memory resource (this takes 2-3 minutes)...")
        memory = memory_client.create_memory_and_wait(
            name=MEMORY_NAME,
            strategies=strategies,
            description="Memory for travel planner agent",
            event_expiry_days=90,
        )
        memory_id = memory["id"]
        print(f"✅ Memory created: {memory_id}")

        ssm.put_parameter(Name=SSM_PARAM, Value=memory_id, Type="String", Overwrite=True)
        print(f"🔐 Stored in SSM: {SSM_PARAM}")
        print("🎉 Setup completed successfully!")

    except Exception as e:
        if "already exists" in str(e):
            print("📋 Memory already exists")
            memories = memory_client.list_memories()
            memory_id = next((m["id"] for m in memories if MEMORY_NAME in m.get("name", "")), None)
            if memory_id:
                print(f"✅ Using existing memory: {memory_id}")
                ssm.put_parameter(Name=SSM_PARAM, Value=memory_id, Type="String", Overwrite=True)
            else:
                print("❌ Could not find existing memory")
                sys.exit(1)
        else:
            print(f"❌ Error: {str(e)}")
            sys.exit(1)


if __name__ == "__main__":
    create_memory()
