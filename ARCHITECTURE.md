# Twiggy AI – System Architecture

## 1. Overview

Twiggy AI is an AI-powered food discovery and ordering assistant built using React, FastAPI, Python, SQLite, Groq AI and Model Context Protocol (MCP).

It allows users to discover dishes, receive recommendations, manage shopping carts, preview orders, confirm orders, track orders and request cancellations through natural-language conversations.

## 2. Technology Stack

- Frontend: React.js, Vite, HTML, CSS and JavaScript
- Backend: Python and FastAPI
- Database: SQLite
- AI Provider: Groq API
- AI Model: openai/gpt-oss-20b
- AI Integration: Groq Python SDK
- Tool Integration: Model Context Protocol (MCP)
- API Documentation: Swagger UI
- Frontend Hosting: Vercel
- Backend Hosting: Render

## 3. High-Level Architecture

```text
                  USER
                    |
                    v
             REACT FRONTEND
                  VITE
                    |
               HTTP / REST
                    |
                    v
              FASTAPI BACKEND
                    |
          +---------+----------+
          |         |          |
          v         v          v
      CHAT AGENT  DISH AGENT  RESTAURANT
          |         |          AGENT
          |         |
          v         v
       GROQ API   DISH DATA
       GPT-OSS
       20B MODEL
          |
          |
    +-----+----------------+
    |                      |
    v                      v
 CART MODULE           ORDER MODULE
    |                      |
    +----------+-----------+
               |
               v
          SQLITE DATABASE

               MCP SERVER
                   |
                   v
          BACKEND TOOL FUNCTIONS
```

## 4. Backend Components

### Restaurant Agent
Handles restaurant discovery and restaurant-related recommendations.

### Dish Agent
Processes dish recommendations using filters such as:
- City
- Budget
- Vegetarian preference
- Food preferences
- Other available dish attributes

### Chat Agent
Acts as the conversational interface. It processes natural-language queries and coordinates food recommendations, cart operations and order workflows.

For general conversational responses, it uses the Groq API with the GPT-OSS 20B model.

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
Uses SQLite for storing and retrieving application data, including food and ordering information.

## 5. AI Integration

Twiggy AI integrates the Groq API using the Groq Python SDK.

The deployed conversational model is:

**openai/gpt-oss-20b**

The AI assistant supports natural-language conversations and general food-related queries.

Structured application operations, such as dish matching, cart management and order processing, are handled by backend functions rather than relying solely on generated AI responses.

The API key is configured through environment variables and is not intended to be committed to the public repository.

## 6. MCP Integration

Twiggy AI includes a Model Context Protocol server that exposes backend functionality through dedicated tools.

These tools allow MCP-compatible clients to interact with application capabilities such as:
- Restaurant discovery
- Dish recommendations
- Cart management
- Order operations

The MCP server can be tested using MCP Inspector.

## 7. Logical Data Model

The application's data is organized around the following logical entities:

### Restaurant
- Restaurant identifier
- Restaurant name
- City

### Dish
- Dish identifier
- Dish name
- Price
- Restaurant association
- Dietary attributes
- Spice level
- Preparation time
- Available allergen information

### Cart Item
- Selected dish
- Quantity
- Price information

### Order
- Order identifier
- Order items
- Quantities
- Total amount
- Order status

### Relationships

- A restaurant can be associated with multiple dishes.
- A cart can contain multiple selected dishes.
- An order can contain multiple order items.
- Each order has a trackable status.

This is a logical representation of the application's data model.

## 8. Order Workflow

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

## 9. Safety and Reliability

- Users review orders before confirmation.
- Explicit confirmation is required before placing orders.
- Invalid order status transitions are rejected.
- Cancellation is subject to order status.
- Missing allergen information is not treated as proof that a dish is allergen-free.
- Allergen information is displayed with appropriate verification and completeness warnings.
- API keys are configured through environment variables.

## 10. Deployment Architecture

- React frontend is deployed on Vercel.
- FastAPI backend is deployed on Render.
- Groq provides conversational AI functionality.
- SQLite provides application data storage.

**Database limitation:** The current Render deployment uses SQLite without a configured persistent disk. Data may be lost when the service restarts or is redeployed. Persistent database storage is a future improvement.

## 11. Design Trade-offs

### SQLite
SQLite provides simple, lightweight database management and avoids the complexity of maintaining a separate database server.

Trade-off: It is less suitable for concurrent production workloads and the current Render deployment does not guarantee persistent storage.

### Groq API
Using Groq provides access to a hosted language model without requiring local model hosting.

Trade-off: AI responses depend on API availability, network connectivity and API usage limits.

### Modular Backend
Separating chat, recommendation, cart and order functionality makes the application easier to maintain and extend.

Trade-off: Additional modules require clear interfaces and coordination.

### MCP Integration
MCP exposes backend capabilities through standardized tools for compatible clients.

Trade-off: Tool definitions and backend behavior must remain synchronized.

## 12. Future Improvements

- Persistent database storage
- User authentication
- User-specific conversation sessions
- Improved recommendation accuracy
- Expanded automated testing
- Better monitoring and error handling
- Enhanced database scalability

## 13. Conclusion

Twiggy AI combines conversational AI, food recommendations and practical ordering workflows into a single application.

Its modular architecture separates frontend interactions, backend functionality, database operations and AI integration, making the system easier to maintain and extend.