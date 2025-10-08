import logging
import uuid
import boto3
from bedrock_agentcore.memory import MemoryClient
from bedrock_agentcore.memory.constants import StrategyType
from boto3.session import Session
from strands.hooks import AfterInvocationEvent, HookProvider, HookRegistry, MessageAddedEvent

boto_session = Session()
REGION = boto_session.region_name
logger = logging.getLogger(__name__)

ACTOR_ID = "traveler_001"
SESSION_ID = str(uuid.uuid4())

memory_client = MemoryClient(region_name=REGION)


def get_ssm_parameter(param_name: str) -> str:
    ssm = boto3.client("ssm", region_name=REGION)
    return ssm.get_parameter(Name=param_name)["Parameter"]["Value"]


def create_or_get_memory_resource():
    try:
        memory_id = get_ssm_parameter("/app/travelplanner/agentcore/memory_id")
        memory_client.gmcp_client.get_memory(memoryId=memory_id)
        return memory_id
    except:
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
        print("Creating AgentCore Memory resources...")
        response = memory_client.create_memory_and_wait(
            name="TravelPlannerMemory",
            description="Travel planner agent memory",
            strategies=strategies,
            event_expiry_days=90,
        )
        return response["id"]


class TravelMemoryHooks(HookProvider):
    """Memory hooks for travel planner agent"""

    def __init__(self, memory_id: str, client: MemoryClient, actor_id: str, session_id: str):
        self.memory_id = memory_id
        self.client = client
        self.actor_id = actor_id
        self.session_id = session_id
        self.namespaces = {
            i["type"]: i["namespaces"][0]
            for i in self.client.get_memory_strategies(self.memory_id)
        }

    def retrieve_travel_context(self, event: MessageAddedEvent):
        """Retrieve travel context before processing query"""
        messages = event.agent.messages
        if messages[-1]["role"] == "user" and "toolResult" not in messages[-1]["content"][0]:
            user_query = messages[-1]["content"][0]["text"]

            try:
                all_context = []
                for context_type, namespace in self.namespaces.items():
                    memories = self.client.retrieve_memories(
                        memory_id=self.memory_id,
                        namespace=namespace.format(actorId=self.actor_id),
                        query=user_query,
                        top_k=3,
                    )
                    for memory in memories:
                        if isinstance(memory, dict):
                            content = memory.get("content", {})
                            if isinstance(content, dict):
                                text = content.get("text", "").strip()
                                if text:
                                    all_context.append(f"[{context_type.upper()}] {text}")

                if all_context:
                    context_text = "\n".join(all_context)
                    original_text = messages[-1]["content"][0]["text"]
                    messages[-1]["content"][0]["text"] = f"Travel Context:\n{context_text}\n\n{original_text}"
                    logger.info(f"Retrieved {len(all_context)} travel context items")

            except Exception as e:
                logger.error(f"Failed to retrieve travel context: {e}")

    def save_travel_interaction(self, event: AfterInvocationEvent):
        """Save travel interaction after agent response"""
        try:
            messages = event.agent.messages
            if len(messages) >= 2 and messages[-1]["role"] == "assistant":
                user_query = None
                agent_response = None

                for msg in reversed(messages):
                    if msg["role"] == "assistant" and not agent_response:
                        agent_response = msg["content"][0]["text"]
                    elif msg["role"] == "user" and not user_query and "toolResult" not in msg["content"][0]:
                        user_query = msg["content"][0]["text"]
                        break

                if user_query and agent_response:
                    self.client.create_event(
                        memory_id=self.memory_id,
                        actor_id=self.actor_id,
                        session_id=self.session_id,
                        messages=[
                            (user_query, "USER"),
                            (agent_response, "ASSISTANT"),
                        ],
                    )
                    logger.info("Saved travel interaction to memory")

        except Exception as e:
            logger.error(f"Failed to save travel interaction: {e}")

    def register_hooks(self, registry: HookRegistry) -> None:
        """Register travel memory hooks"""
        registry.add_callback(MessageAddedEvent, self.retrieve_travel_context)
        registry.add_callback(AfterInvocationEvent, self.save_travel_interaction)
        logger.info("Travel memory hooks registered")


def get_memory_hooks():
    """Setup memory resource and return Memory hooks for agent"""
    memory_id = create_or_get_memory_resource()
    return TravelMemoryHooks(
        memory_id=memory_id,
        client=memory_client,
        actor_id=ACTOR_ID,
        session_id=SESSION_ID,
    )
