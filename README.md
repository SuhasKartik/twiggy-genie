
# Twiggy Genie

An AI-powered food ordering assistant built using
OpenAI, Model Context Protocol (MCP), FastAPI,
and Neon PostgreSQL.

Built for the Accio AI India Open competition.

## Overview

Twiggy Genie enables users to discover restaurants,
find suitable dishes, manage carts, confirm orders,
and track simulated deliveries using natural language.

The application exposes a Commerce REST API and an
authenticated remote MCP server. Its streaming web
assistant uses the same MCP tools.

## Key Features

- Natural-language food discovery
- Dietary and allergen filtering
- Budget and delivery-time constraints
- Authenticated user profiles
- Isolated user carts and orders
- Multi-turn conversational memory
- Real-time AI response streaming
- Visible MCP tool activity
- Live shopping cart
- Explicit checkout confirmation
- Additional approval for orders above INR 2000
- Simulated order tracking and cancellation

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python 3.11, FastAPI |
| Database | Neon PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| AI | OpenAI GPT-4.1-mini |
| Protocol | MCP Streamable HTTP |
| Authentication | JWT and Argon2 |
| Frontend | HTML, CSS, JavaScript |
| Streaming | Server-Sent Events |
| Testing | Pytest and HTTP/MCP integration tests |

## Catalogue

The provided competition dataset contains:

- 120 restaurants
- 3,000 dishes
- 6 Indian cities
- 40 evaluation intents

Supported cities:

Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.

The dataset is not included in this repository.
Use the original competition dataset for local seeding.

## Local Setup

Clone the repository:

    git clone https://github.com/SuhasKartik/twiggy-genie.git
    cd twiggy-genie

Create a Python virtual environment:

    python3.11 -m venv .venv
    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

Create the environment configuration:

    cp .env.example .env

Populate the environment variables with your own
Neon PostgreSQL credentials, JWT secret and OpenAI API key.

Apply database migrations:

    alembic upgrade head

Extract the official competition dataset into data/
and seed the database:

    python -m scripts.seed

Start the application:

    uvicorn app.main:app --host 127.0.0.1 --port 8001

Open:

- Web application: http://127.0.0.1:8001
- API documentation: http://127.0.0.1:8001/docs
- Health check: http://127.0.0.1:8001/api/health
- MCP endpoint: http://127.0.0.1:8001/mcp

## MCP Integration

Transport: Streamable HTTP

Endpoint: /mcp

Authentication: Bearer JWT

### Available Tools

| Tool | Purpose |
|---|---|
| search_restaurants | Discover matching restaurants and dishes |
| get_menu | Retrieve filtered restaurant menus |
| add_to_cart | Add, update or remove cart items |
| view_cart | Retrieve current cart |
| preview_order | Generate an order confirmation preview |
| place_order | Place an explicitly approved simulated order |
| track_order | Retrieve order status |
| cancel_order | Cancel an eligible order |

### Evaluation Authentication

POST /api/eval/token

Example request:

    {
      "diet": "veg",
      "allergens": ["peanut"],
      "city": "Bengaluru",
      "budget": 300
    }

The endpoint creates an isolated evaluation user
and returns an authentication token.

Use the token in the Authorization header:

    Authorization: Bearer YOUR_TOKEN

## Example User Journey

1. Find spicy vegetarian food under INR 300,
   with no listed peanut allergen, within 30 minutes.
2. Select a dish and quantity.
3. Review the live cart.
4. Type Checkout.
5. Review the order preview.
6. Type Yes, confirm.
7. Track the simulated order.

## Safety Architecture

Safety checks are enforced in backend services,
not solely through language-model instructions.

- Saved dietary restrictions
- Listed allergen exclusion
- Budget validation
- Restaurant availability checks
- User ownership validation
- Cart version validation
- Expiring confirmation tokens
- Confirmation replay protection
- Explicit order approval
- Additional high-value approval

Restaurant and menu content is treated as untrusted data.

## Evaluation Results

The initial official benchmark executed all 40 intents.

| Metric | Result |
|---|---:|
| Intents executed | 40/40 |
| Execution errors | 0 |
| Detected tool-level violations | 0 |
| Unauthorized orders | 0 |
| Average wall latency | 6.018 seconds |
| Average MCP tool calls | 0.7 |
| Total tokens | 129,919 |
| Automated passes | 1 |
| Cases requiring manual review | 39 |

Manual review identified conversational safety
and food discovery limitations.

After strengthening the agent instructions and
integrating authenticated user profiles, nine targeted
regression cases were executed.

- Satisfactory responses: 7/9
- Partial response: 1/9
- Needs improvement: 1/9
- Execution errors: 0
- Unauthorized orders: 0

These are separate targeted regression results,
not a full post-fix benchmark success rate.

Evaluation scripts are available in evals/.

Run the official evaluation:

    python -m evals.run_evaluations

Run targeted regression:

    python -m evals.run_safety_regression

## Limitations

- Orders and deliveries are simulated.
- No real payments are processed.
- Delivery estimates use city-centre distance estimates.
- Catalogue allergens cannot establish absence of
  cross-contamination.
- Language-model responses may contain inaccuracies.
- Conversation memory is currently process-local.
- Single-worker deployment is required for memory consistency.
- Production-grade abuse prevention and rate limiting
  require further work.
- The full post-fix official benchmark remains pending.

## Author

G Suhas Kartik

## Live Deployment

- Web application: https://twiggy-genie-dn1k.onrender.com
- API documentation: https://twiggy-genie-dn1k.onrender.com/docs
- Health endpoint: https://twiggy-genie-dn1k.onrender.com/api/health
- MCP endpoint: https://twiggy-genie-dn1k.onrender.com/mcp
- Evaluation authentication: POST /api/eval/token

### Remote MCP Verification

Verified using the official Python MCP SDK:

- Unauthenticated requests rejected with HTTP 401
- Remote evaluation token generation successful
- Remote MCP session initialization successful
- All eight mandatory tools discovered
- Authenticated view_cart invocation successful

### Hosting

Render Free web service with Neon PostgreSQL.

Basic process-local API rate limiting is enabled.
The free instance may experience cold starts after inactivity.
