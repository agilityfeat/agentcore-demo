from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel
from strands.tools import tool
from travel_memory import get_memory_hooks
import os

MODEL_ID = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"

SYSTEM_PROMPT = """You are a helpful travel planning assistant.
Your role is to help users plan their trips by:
- Searching for available flights
- Providing destination information
- Remembering user preferences and past conversations
- Offering personalized travel recommendations

Use the available tools to provide accurate information."""


@tool
def search_flights(origin: str, destination: str, date: str) -> str:
    """Search for available flights between two cities.
    
    Args:
        origin: Departure city (e.g., 'New York', 'London')
        destination: Arrival city (e.g., 'Paris', 'Tokyo')
        date: Travel date in YYYY-MM-DD format
    
    Returns:
        Available flight options with prices and times
    """
    flights = {
        ("New York", "Paris"): [
            {"airline": "Air France", "departure": "10:00 AM", "arrival": "11:30 PM", "price": "$650"},
            {"airline": "Delta", "departure": "6:00 PM", "arrival": "7:30 AM+1", "price": "$720"}
        ],
        ("London", "Tokyo"): [
            {"airline": "British Airways", "departure": "1:00 PM", "arrival": "9:00 AM+1", "price": "$890"},
            {"airline": "Japan Airlines", "departure": "11:00 AM", "arrival": "7:00 AM+1", "price": "$850"}
        ],
        ("Los Angeles", "Sydney"): [
            {"airline": "Qantas", "departure": "9:00 PM", "arrival": "6:00 AM+2", "price": "$1100"},
            {"airline": "United", "departure": "10:30 PM", "arrival": "7:30 AM+2", "price": "$1050"}
        ]
    }
    
    key = (origin, destination)
    if key in flights:
        result = f"Flights from {origin} to {destination} on {date}:\n\n"
        for flight in flights[key]:
            result += f"• {flight['airline']}: Departs {flight['departure']}, Arrives {flight['arrival']} - {flight['price']}\n"
        return result
    
    return f"No direct flights found from {origin} to {destination}. Try nearby airports or connecting flights."


@tool
def get_destination_info(city: str) -> str:
    """Get information about a travel destination.
    
    Args:
        city: Destination city name (e.g., 'Paris', 'Tokyo', 'Sydney')
    
    Returns:
        Destination information including attractions, weather, and tips
    """
    destinations = {
        "Paris": {
            "attractions": "Eiffel Tower, Louvre Museum, Notre-Dame, Arc de Triomphe",
            "weather": "Mild climate, best to visit Apr-Jun or Sep-Oct",
            "currency": "Euro (EUR)",
            "language": "French",
            "tips": "Metro is the best way to get around. Book museums in advance."
        },
        "Tokyo": {
            "attractions": "Senso-ji Temple, Tokyo Tower, Shibuya Crossing, Mount Fuji day trips",
            "weather": "Spring (cherry blossoms) and fall are ideal",
            "currency": "Japanese Yen (JPY)",
            "language": "Japanese",
            "tips": "Get a JR Pass for trains. Cash is still widely used."
        },
        "Sydney": {
            "attractions": "Opera House, Harbour Bridge, Bondi Beach, Blue Mountains",
            "weather": "Summer Dec-Feb, mild winters Jun-Aug",
            "currency": "Australian Dollar (AUD)",
            "language": "English",
            "tips": "Use Opal card for public transport. Sun protection essential."
        },
        "London": {
            "attractions": "Big Ben, Tower of London, British Museum, Buckingham Palace",
            "weather": "Mild but rainy, bring an umbrella year-round",
            "currency": "British Pound (GBP)",
            "language": "English",
            "tips": "Oyster card for tube and buses. Many museums are free."
        },
        "New York": {
            "attractions": "Statue of Liberty, Central Park, Times Square, Empire State Building",
            "weather": "Hot summers, cold winters, spring/fall pleasant",
            "currency": "US Dollar (USD)",
            "language": "English",
            "tips": "Subway is fastest. Walking shoes essential. Book Broadway tickets early."
        }
    }
    
    info = destinations.get(city)
    if not info:
        return f"Destination information for {city} not available. Please try another city."
    
    return f"""Destination Guide - {city}:

• Top Attractions: {info['attractions']}
• Best Time to Visit: {info['weather']}
• Currency: {info['currency']}
• Language: {info['language']}
• Travel Tips: {info['tips']}"""


# Create the agent with memory hooks
model = BedrockModel(model_id=MODEL_ID)
memory_hooks = get_memory_hooks()

agent = Agent(
    model=model,
    tools=[search_flights, get_destination_info],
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
