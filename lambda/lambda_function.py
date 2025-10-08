def get_named_parameter(event, name):
    """Extract named parameter from event"""
    return event.get(name)


def search_flights(origin, destination, date):
    """Search for available flights"""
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
    
    return f"No direct flights found from {origin} to {destination}."


def get_destination_info(city):
    """Get destination information"""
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
        return f"Destination information for {city} not available."
    
    return f"""Destination Guide - {city}:

• Top Attractions: {info['attractions']}
• Best Time to Visit: {info['weather']}
• Currency: {info['currency']}
• Language: {info['language']}
• Travel Tips: {info['tips']}"""


def lambda_handler(event, context):
    """Lambda handler for travel planner tools"""
    print(f"Event: {event}")
    print(f"Context: {context}")
    
    # Gateway passes tool name via context
    extended_tool_name = context.client_context.custom["bedrockAgentCoreToolName"]
    tool_name = extended_tool_name.split("___")[1]
    
    print(f"Tool name: {tool_name}")
    
    if tool_name == "search_flights":
        origin = get_named_parameter(event, "origin")
        destination = get_named_parameter(event, "destination")
        date = get_named_parameter(event, "date")
        
        if not origin or not destination or not date:
            return {"statusCode": 400, "body": "Missing required parameters"}
        
        result = search_flights(origin, destination, date)
        return {"statusCode": 200, "body": result}
    
    elif tool_name == "get_destination_info":
        city = get_named_parameter(event, "city")
        
        if not city:
            return {"statusCode": 400, "body": "Missing city parameter"}
        
        result = get_destination_info(city)
        return {"statusCode": 200, "body": result}
    
    return {"statusCode": 400, "body": f"Unknown tool: {tool_name}"}
