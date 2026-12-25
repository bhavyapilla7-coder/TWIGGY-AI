import asyncio
import ollama
import json

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


def display_result(result):

    print("\nTwiggy:")

    for item in result.content:

        if not hasattr(item, "text"):
            continue

        try:
            data = json.loads(item.text)

            if isinstance(data, dict):

                if "message" in data:
                    print(data["message"])

                if "name" in data:
                    print_dish(data)

                if "results" in data:
                    for dish in data["results"]:
                        print_dish(dish)

                if "items" in data:
                    for dish in data["items"]:
                        print_dish(dish)

            elif isinstance(data, list):

                for dish in data:
                    print_dish(dish)

        except json.JSONDecodeError:
            print(item.text)


def print_dish(dish):

    print(f"\n🍽️ {dish.get('name', 'Unknown item')}")
    print(f"   Price: ₹{dish.get('price', 0)}")

    if "quantity" in dish:
        print(f"   Quantity: {dish.get('quantity')}")

    if "restaurant_name" in dish:
        print(f"   Restaurant: {dish.get('restaurant_name')}")

    if "cuisine" in dish:
        print(f"   Cuisine: {dish.get('cuisine')}")

    if "restaurant_rating" in dish:
        print(f"   Rating: {dish.get('restaurant_rating')}")


async def main():

    server_params = StdioServerParameters(
        command="python",
        args=["-m", "backend.mcp_server"]
    )

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            response = await session.list_tools()

            tools_for_ollama = []

            for tool in response.tools:

                tools_for_ollama.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                })

            print("\nConnected to Twiggy MCP Server!")
            print("\nAvailable tools:")

            for tool in response.tools:
                print("-", tool.name)

            while True:

                user_query = input("\nYou: ").strip()

                if user_query.lower() in ["exit", "quit", "bye"]:
                    print("Twiggy: Goodbye!")
                    break

                if not user_query:
                    continue

                ai_response = ollama.chat(
                    model="llama3.2:3b",
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are Twiggy AI, a food ordering assistant. "
                                "Select the most appropriate available tool. "
                                "Use tools for restaurant and food information. "
                                "Never invent restaurant or dish information. "
                                "Preserve exact user requirements, numbers, "
                                "prices, ratings, dietary preferences and ingredients. "
                                "Pass the complete original query to recommend_dishes. "
                                "Never confirm an order automatically."
                            )
                        },
                        {
                            "role": "user",
                            "content": user_query
                        }
                    ],
                    tools=tools_for_ollama
                )

                tool_calls = ai_response["message"].tool_calls

                if tool_calls:

                    for tool_call in tool_calls:

                        tool_name = tool_call.function.name
                        arguments = tool_call.function.arguments

                        print("\nSelected tool:", tool_name)
                        print("Arguments:", arguments)

                        if tool_name == "confirm_order":
                            print(
                                "Twiggy: Please review your order "
                                "before confirming it."
                            )
                            continue

                        if tool_name == "recommend_dishes" and "allerg" in user_query.lower():
                              arguments["query"] = user_query

                        result = await session.call_tool(
                           tool_name,
                            arguments=arguments
                     )

                        display_result(result)

                else:

                    print(
                        "\nTwiggy:",
                        ai_response["message"].content
                    )


if __name__ == "__main__":
    asyncio.run(main())