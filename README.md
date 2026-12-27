# 🍽️ Twiggy AI
### Your Personal AI-Powered Food Ordering Assistant

Twiggy AI is an intelligent food discovery and ordering platform that allows users to find restaurants, explore dishes, manage shopping carts, and place orders through natural-language conversations.

It combines AI-powered recommendations, conversational interactions, and food-ordering functionalities into one platform.

## ✨ Key Features

### 🤖 AI-Powered Recommendations
- Natural-language food recommendations.
- Restaurant and dish discovery.
- Budget-based filtering.
- City-based restaurant search.
- Vegetarian and non-vegetarian filtering.
- Conversational follow-up filters that retain previous preferences.

### 🛒 Food Ordering
- Browse restaurants and menus.
- Add, remove, and update cart items.
- View cart summaries.
- Preview orders before confirmation.
- Explicit order confirmation.
- Order cancellation.
- Order history and tracking.
- Order cancellation with explicit user confirmation.
- Order status progression validation.
- Invalid status transition prevention.

### 🛡️ Safety
- Allergen information warnings.
- No assumption that missing allergen information means allergen-free.
- Order preview before confirmation.
- Explicit confirmation before placing orders.

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React.js, Vite, HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI Model | Ollama, Llama 3.2 (3B) |
| AI Integration | Model Context Protocol (MCP) |
| API Documentation | Swagger UI |

## 🏗️ Project Architecture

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
       +-------+-------+
       |       |       |
       v       v       v
   RESTAURANT  DISH    CART &
   MODULE      AGENT   ORDERS
       |       |       |
       +-------+-------+
               |
               v
          SQLITE DB
               |
               v
        AI CHAT AGENT
               |
          OLLAMA
         LLAMA 3.2
               |
               v
          MCP SERVER
```

## 🚀 Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/bhavyapilla7-coder/TWIGGY-AI.git

cd TWIGGY-AI
```

### 2. Set up the Python environment

```bash
python -m venv venv
```

Activate the environment on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up Ollama

Install Ollama and download the required model:

```bash
ollama pull llama3.2:3b
```

Ensure Ollama is running before using AI chat functionality.

### 5. Start the backend

From the project root:

```bash
uvicorn backend.main:app --reload
```

Backend:

```text
http://localhost:8000
```

Swagger API documentation:

```text
http://localhost:8000/docs
```

### 6. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend:

```text
http://localhost:5173
```

## 🔄 How Twiggy AI Works

1. Users interact with Twiggy through the React frontend.
2. Requests are sent to the FastAPI backend.
3. The backend processes restaurant, dish, cart, and order operations.
4. The AI assistant interprets natural-language queries.
5. Ollama powers the conversational AI functionality.
6. MCP exposes backend capabilities through dedicated tools.
7. Results are returned to the frontend.
8. Users can review and confirm their orders.

## 🔌 MCP Integration

Twiggy AI includes a Model Context Protocol server.

The MCP server exposes tools for interacting with backend functionalities, including:

- Restaurant listing.
- Menu retrieval.
- Dish recommendations.
- Cart management.
- Order preview and confirmation.
- Order history.
- Order tracking.

The MCP server can be tested using MCP Inspector:

```bash
npx -y @modelcontextprotocol/inspector python -m backend.mcp_server
```

## 📁 Project Structure

```text
TWIGGY-AI/
│
├── backend/
│   ├── main.py
│   ├── agent.py
│   ├── dish_agent.py
│   ├── chat_agent.py
│   ├── cart.py
│   ├── orders.py
│   ├── database.py
│   └── mcp_server.py
│
├── frontend/
│   └── src/
│
├── data/
│   ├── restaurants.json
│   └── dishes.json
│
├── requirements.txt
└── README.md
```

## 📌 Current Development Status

Twiggy AI is a functional prototype with the following implemented features:

- Restaurant recommendations.
- AI-powered dish recommendations.
- Conversational filtering and follow-up queries.
- Restaurant and menu browsing.
- Shopping cart management.
- Order preview and confirmation.
- Order history and tracking.
- FastAPI endpoints.
- MCP server integration.
- React frontend integration.

## 🔮 Future Improvements

- User-specific conversation sessions.
- Improved recommendation accuracy.
- Enhanced dataset validation.
- Comprehensive automated testing.
- Improved authentication and security.
- Production deployment.

## ⚠️ Important Disclaimer

Twiggy AI is currently a prototype.

Allergen information may be incomplete or unverified. Users should contact restaurants directly to confirm ingredients and potential cross-contact risks.

## 👩‍💻 Developer

**Bhavya Pilla**

GitHub: https://github.com/bhavyapilla7-coder

---

*Twiggy AI — Making food discovery smarter, simpler, and more conversational.*