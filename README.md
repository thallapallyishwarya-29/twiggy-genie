
# 🍽️ Twiggy Genie

### AI-Powered Food Ordering Assistant

Twiggy Genie is an AI-powered food discovery and ordering platform built using React, FastAPI, Gemini AI and the Model Context Protocol (MCP).

It helps users discover restaurants, explore menus, receive personalized food recommendations, manage shopping carts and place orders with explicit confirmation.

## ✨ Features

### 1. Personalized Food Discovery
- Search restaurants by city and cuisine.
- Explore restaurant menus and dish details.
- Filter recommendations using dietary preferences.
- Consider user budgets and food preferences.

### 2. User Profile
- Create a personalized food profile.
- Save dietary preferences and allergen restrictions.
- Generate an authentication token for user sessions.

### 3. AI Food Assistant — Genie
- Powered by Google's Gemini API.
- Understands natural-language food requests.
- Uses MCP tools to retrieve restaurant and menu information.
- Provides personalized recommendations.
- Displays expandable MCP tool traces.

### 4. Food Safety
- Checks dietary compatibility.
- Blocks dishes that conflict with saved allergen restrictions.
- Revalidates food suitability before adding items to the cart.
- Treats restaurant descriptions as untrusted information.
- Avoids claiming that missing allergen information guarantees safety.

### 5. Shopping Cart
- Add dishes to the cart.
- View cart items and quantities.
- Calculate order totals.

### 6. Order Management
- Preview orders before placing them.
- Generate order confirmation IDs.
- Require explicit confirmation before order placement.
- Apply additional confirmation for orders above ₹2,000.
- Clear the cart after successful order placement.

### 7. Evaluation
- Includes 40 sample user intents.
- Includes an evaluation runner.
- Generates JSON and CSV evaluation reports.
- Tests dietary preferences, allergens, budgets and order confirmation.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI Model | Google Gemini |
| AI Integration | Google GenAI SDK |
| Tool Integration | Model Context Protocol (MCP) |
| API Communication | REST API, HTTP |

## 📁 Project Structure

```text
twiggy-genie/
│
├── backend/
│   ├── app/
│   ├── .env.example
│   ├── run_evaluation.py
│   └── test_gemini.py
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── data/
│   ├── restaurants.json
│   ├── dishes.json
│   └── intents.json
│
├── evaluation_results/
├── .gitignore
└── README.md
```

## 🚀 Local Setup

### Prerequisites

- Python 3.11 or later
- Node.js and npm
- Google Gemini API key
- Visual Studio Code (recommended)

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd twiggy-genie
```

### 2. Configure the Backend

```powershell
cd backend

python -m venv venv

.\venv\Scripts\Activate.ps1
```

Install the backend dependencies:

```powershell
pip install fastapi "uvicorn[standard]" sqlalchemy "pydantic[email]" "python-jose[cryptography]" "passlib[bcrypt]" python-multipart httpx "mcp<2" google-genai python-dotenv
```

Create a `.env` file inside the backend folder using `.env.example`.

Add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Start the backend:

```powershell
python -m uvicorn app.main:app
```

Backend address:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

### 3. Configure the Frontend

Open a second terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend address:

http://localhost:5173

## 🔌 MCP Integration

Twiggy Genie uses a Streamable HTTP MCP server.

The MCP endpoint is:

```text
http://127.0.0.1:8000/mcp
```

MCP tools include:

- search_restaurants
- get_menu
- add_to_cart
- view_cart
- preview_order
- place_order

The tools allow Genie to interact with the food-ordering backend.

## 🧪 Evaluation

The sample evaluation dataset is available at:

```text
data/intents.json
```

It contains 40 sample user scenarios.

To run the first 25 scenarios:

```powershell
cd backend

python run_evaluation.py --limit 25
```

The evaluation generates JSON and CSV reports inside:

```text
evaluation_results/
```

Gemini API free-tier rate limits may require additional waiting between tests.

Evaluation results should be reported using the actual saved test results, including any failed or manually reviewed cases.

## 🔐 Security Notes

- Never commit the actual `.env` file.
- Never expose your Gemini API key.
- Use `.env.example` for environment configuration.
- Orders require explicit confirmation.
- User-specific actions use bearer-token authentication.
- Dietary and allergen checks are enforced by the backend.

## ⚠️ Current Limitations

- Restaurant orders are currently recorded in the local application database.
- No real restaurant payment or delivery-provider integration is claimed.
- Allergen information depends on the supplied dataset and may be incomplete.
- Gemini API usage is subject to the account's quota and rate limits.
- Live deployment and production hosting must be configured separately.

## 👩‍💻 Project Information

**Project:** Twiggy Genie  
**Category:** AI Food Ordering / AI Agent  
**AI Model:** Google Gemini  
**Protocol:** Model Context Protocol (MCP)  
**Challenge:** India AI Open Round 2

**GitHub Repository:** YOUR_GITHUB_REPOSITORY_URL

**Live Demo:** TO BE ADDED AFTER DEPLOYMENT
