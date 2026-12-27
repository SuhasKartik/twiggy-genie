
# Twiggy Genie - System Architecture

## Architecture Overview

    Browser / External MCP Client
                |
                v
        FastAPI Application
                |
        +-------+--------+
        |                |
    Streaming Chat    MCP Server
        |                |
    OpenAI Agent --------+
                         |
                 Commerce Services
                         |
                  Safety Guardrails
                         |
                     SQLAlchemy
                         |
                  Neon PostgreSQL

## Components

### 1. Commerce API

FastAPI exposes authenticated endpoints for:

- User registration and login
- Evaluation token generation
- Restaurant discovery
- Menu retrieval
- Cart management
- Order preview and placement
- Order tracking and cancellation

### 2. MCP Server

The MCP server uses the official Python MCP SDK
with Streamable HTTP transport.

All eight mandatory tools share the Commerce
service layer.

Bearer JWT authentication identifies the user
for every MCP request.

### 3. AI Agent

The OpenAI-powered agent discovers MCP tools
and invokes them based on user requests.

It maintains conversation history and active
conversation restrictions.

Authenticated profile context includes city,
diet, allergens and budget.

The model cannot directly invoke order placement.
Checkout is controlled by deterministic Python logic.

### 4. Safety Guardrails

Backend validation enforces:

- Dietary compatibility
- Listed allergen restrictions
- Budget constraints
- Restaurant availability
- Cart and order ownership
- Conversation restrictions supplied by Genie

Model instructions provide additional conversational
guidance but are not the sole safety mechanism.

### 5. Checkout Controller

Order lifecycle:

    Cart
      |
    Preview
      |
    Explicit approval
      |
    Additional approval if above INR 2000
      |
    Order placement

Confirmation records bind approval to the user,
cart version, order snapshot and expiry time.

Order placement consumes the confirmation and
clears the cart within a database transaction.

### 6. Database

Core entities:

- Restaurant
- Dish
- User
- Cart
- CartItem
- OrderConfirmation
- Order
- OrderItem

PostgreSQL constraints and transaction locking
support data integrity and user isolation.

Alembic manages database migrations.

### 7. Streaming Frontend

The browser receives Server-Sent Events:

- status
- text_delta
- tool_start
- tool_end
- done
- error

The interface displays conversation responses,
live tool activity, cart contents and order status.

### 8. Order Simulator

    PLACED
       |
    ACCEPTED
       |
    PREPARING
       |
    OUT_FOR_DELIVERY
       |
    DELIVERED

Eligible early-stage orders can be cancelled.

Delivery progression is accelerated for demonstration.

## Deployment

The application is designed for a single-worker
Python web service backed by Neon PostgreSQL.

The internal AI agent communicates with the MCP
endpoint over HTTP.

Environment variables supply database credentials,
JWT signing configuration and the OpenAI API key.

## Known Limitations

- In-memory conversation state is not distributed.
- Delivery estimates are simulated.
- No payment gateway or real restaurant fulfilment.
- Allergen metadata does not guarantee food safety.
- Production-grade rate limiting remains pending.
- Language-model behavior requires continued evaluation.
