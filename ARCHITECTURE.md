# Twiggy AI – System Architecture

## 1. Overview

Twiggy AI is an AI-powered food discovery and ordering assistant built using React, FastAPI, Python, SQLite, Ollama and Model Context Protocol (MCP).

The system allows users to discover restaurants, receive personalized dish recommendations, manage carts and place and track orders through natural-language conversations.

## 2. Technology Stack

- Frontend: React.js, Vite, HTML, CSS and JavaScript
- Backend: Python and FastAPI
- Database: SQLite
- AI Model: Llama 3.2 (3B) through Ollama
- AI Integration: Model Context Protocol (MCP)
- API Documentation: Swagger UI

## 3. High-Level Architecture

```text
              USER
                |
                v
         REACT FRONTEND
             (Vite)
                |
                v
          FASTAPI BACKEND
                |
       +--------+---------+
       |        |         |
       v        v         v
  RESTAURANT   DISH     CART AND
    AGENT      AGENT    ORDER MODULES
       |        |         |
       +--------+---------+
                |
                v
           SQLITE DATABASE

          CONVERSATIONAL AI
                |
                v
           OLLAMA MODEL
           LLAMA 3.2 (3B)

           MCP SERVER
                |
                v
        BACKEND FUNCTIONALITY
```

## 4. Backend Components

### Restaurant Agent
Handles restaurant discovery and restaurant-related recommendations.

### Dish Agent
Processes dish recommendations using user preferences such as:
- Budget
- City
- Vegetarian preference
- Food preferences
- Other conversational filters

### Chat Agent
Acts as the conversational interface. It interprets user queries and coordinates restaurant discovery, dish recommendations, cart operations and order workflows.

### Cart Module
Handles:
- Adding items
- Removing items
- Updating quantities
- Viewing cart contents
- Clearing the cart
- Calculating cart summaries

### Order Module
Handles:
- Order previews
- Explicit order confirmation
- Order placement
- Order history
- Order tracking
- Order cancellation
- Order status updates and progression validation

### Database Module
Provides database connectivity and supports persistent storage of application data using SQLite.

## 5. AI Integration

Twiggy AI uses Ollama with the Llama 3.2 (3B) model for conversational AI functionality.

The AI integration enables natural-language interactions and helps users interact with the food discovery and ordering system.

## 6. MCP Integration

Twiggy AI includes a Model Context Protocol server that exposes backend capabilities through dedicated tools.

These tools allow MCP-compatible clients to interact with restaurant discovery, dish recommendations, cart management and order operations.

The MCP server can be tested using MCP Inspector.

## 7. Order Workflow

1. User searches for food using natural language.
2. Twiggy recommends matching dishes.
3. User selects a dish.
4. The selected dish is added to the cart.
5. User reviews the cart.
6. Twiggy generates an order preview.
7. User explicitly confirms the order.
8. The order is stored and can be tracked.
9. Users can request cancellation when eligible.
10. Order status updates are validated to prevent invalid progression.

## 8. Safety and Reliability

- Users review orders before confirmation.
- Explicit confirmation is required before placing orders.
- Invalid order status transitions are rejected.
- Cancellation is subject to order status.
- Missing allergen information is not treated as proof that a dish is allergen-free.
- Allergen information is presented with a completeness disclaimer.

## 9. Future Improvements

- User authentication
- User-specific conversation sessions
- Improved recommendation accuracy
- Expanded automated testing
- Production deployment
- Enhanced database scalability

## 10. Conclusion

Twiggy AI combines conversational AI, food recommendations and practical ordering workflows into a single application.

Its modular architecture separates frontend interactions, backend functionality, database operations and AI integration, making the system easier to maintain and extend.