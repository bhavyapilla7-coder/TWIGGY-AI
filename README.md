# 🍽️ Twiggy AI
### Your Personal AI-Powered Food Ordering Assistant

Twiggy AI is an AI-powered food discovery and ordering assistant that allows users to discover restaurants, explore dishes, manage shopping carts, and place orders through natural-language conversations.

It combines conversational AI, database-backed recommendations, and food-ordering workflows into one platform.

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
- Order cancellation with confirmation.
- Order history and tracking.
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
| AI Model | Groq API (GPT-OSS 20B) |
| AI Integration | Model Context Protocol (MCP) |
| API Documentation | Swagger UI |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |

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
          +--------+--------+
          |        |        |
          v        v        v
      RESTAURANT  DISH    CART &
       MODULE     AGENT   ORDERS
          |        |        |
          +--------+--------+
                   |
                   v
               SQLITE DB

                   |
                   v
              AI CHAT AGENT
                   |
                   v
                GROQ API
                   |
                   v
             AI RESPONSE

          MCP SERVER
                |
                v
       DEDICATED BACKEND TOOLS
```

## 🚀 Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/bhavyapilla7-coder/TWIGGY-AI.git

cd TWIGGY-AI
```

### 2. Create a Python environment

```bash
python -m venv venv
```

Activate on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Copy the contents of `.env.example` into it.

Add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Never commit your actual API key.

### 5. Start the backend

From the project root:

```bash
uvicorn backend.main:app --reload
```

Backend:

```text
http://localhost:8000
```

Swagger documentation:

```text
http://localhost:8000/docs
```

### 6. Configure the frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create a `.env` file inside the frontend directory:

```env
VITE_API_URL=http://127.0.0.1:8000
```

### 7. Start the frontend

```bash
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
5. Groq API powers conversational AI responses.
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
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── ARCHITECTURE.md
```

## 🌐 Live Deployment

**Frontend:**

https://twiggy-ai-theta.vercel.app/

**Backend:**

https://twiggy-ai-b73f.onrender.com

**API Documentation:**

https://twiggy-ai-b73f.onrender.com/docs

## 📌 Development Status

Implemented and tested features:

- Restaurant recommendations.
- AI-powered dish recommendations.
- Conversational filtering and follow-up queries.
- Restaurant and menu browsing.
- Shopping cart management.
- Order preview and confirmation.
- Order history and tracking.
- Order cancellation.
- FastAPI endpoints.
- MCP server integration.
- React frontend integration.
- Live frontend and backend deployment.

## 🔐 Test Login Information

Twiggy AI currently does not require user authentication.

- No login is required to access the application.
- No test username or password is applicable.

## 🤖 AI Usage Log

### Runtime AI
- Provider: Groq API
- Model: openai/gpt-oss-20b
- Purpose: Conversational responses and general food-related queries.
- Structured recommendations and ordering operations are handled by backend application logic.

### AI Assistance During Development
- ChatGPT was used for coding guidance, debugging assistance, code explanations, documentation and deployment troubleshooting.
- Project code was reviewed, tested and integrated by the developer.

## ⚠️ Important Disclaimer

Twiggy AI is a prototype.

Allergen information may be incomplete or unverified. Users should contact restaurants directly to confirm ingredients and potential cross-contact risks.

The deployed SQLite database uses the hosting instance's filesystem. Persistent storage is not currently configured, so data may be lost after instance restarts or redeployments.

## 👩‍💻 Developer

**Bhavya Pilla**

GitHub: https://github.com/bhavyapilla7-coder

---

*Twiggy AI — Making food discovery smarter, simpler, and more conversational.*