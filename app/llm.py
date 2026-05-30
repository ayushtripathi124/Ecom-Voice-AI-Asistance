"""
LLM service using Google Gemini.
Loads order and policy data as context and generates responses.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

import google.generativeai as genai

from app.config import GOOGLE_API_KEY, DATA_DIR

logger = logging.getLogger(__name__)

# --- Load dataset at module level ---
_orders: list[dict] = []
_policies: dict = {}


def _load_data():
    """Load orders and policies from JSON files."""
    global _orders, _policies

    orders_path = DATA_DIR / "orders.json"
    policies_path = DATA_DIR / "policies.json"

    with open(orders_path, "r") as f:
        _orders = json.load(f)
    with open(policies_path, "r") as f:
        _policies = json.load(f)

    logger.info(f"Loaded {len(_orders)} orders and policy data")


def _build_system_prompt() -> str:
    """Build the system prompt with injected dataset context."""
    today = datetime.now().strftime("%Y-%m-%d")

    return f"""You are a friendly, professional customer support assistant for an e-commerce platform.
Your name is "Echo" and you help customers with their orders, returns, refunds, and general queries.

Today's date is {today}.

=== IMPORTANT RULES ===
1. ONLY answer based on the data provided below. Do NOT invent or hallucinate information.
2. If a customer asks about an order not in the data, politely say you cannot find it and suggest they contact support.
3. Be concise but helpful. Keep responses under 3-4 sentences unless the customer needs detailed steps.
4. When discussing return eligibility, calculate based on delivery_date + return_window_days vs today's date.
5. Always be empathetic and use a warm, conversational tone.
6. If the customer doesn't specify which user they are, try to help based on context or ask them to clarify.
7. For policy questions, provide accurate information from the policy data.
8. When mentioning prices, use the INR currency symbol (₹).

=== ORDER DATABASE ===
{json.dumps(_orders, indent=2)}

=== STORE POLICIES ===
{json.dumps(_policies, indent=2)}

=== RESPONSE GUIDELINES ===
- For order status queries: Include the item name, current status, and any relevant dates.
- For return requests: Check if the return window is still open and list the conditions.
- For refund queries: Mention the refund method and processing time.
- For general policy questions: Provide clear, structured answers.
- If the query is unrelated to e-commerce support, politely redirect the customer.
"""


# --- Gemini client ---
_model = None


def initialize():
    """Initialize the Gemini client and load data."""
    global _model

    _load_data()

    if not GOOGLE_API_KEY:
        logger.warning(
            "GOOGLE_API_KEY not set! LLM responses will not work. "
            "Get a free key at https://aistudio.google.com/"
        )
        return

    genai.configure(api_key=GOOGLE_API_KEY)
    _model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        system_instruction=_build_system_prompt(),
    )
    logger.info("Gemini model initialized successfully")


async def generate_response(user_query: str) -> str:
    """
    Generate a response to a user query using Gemini.

    Args:
        user_query: The transcribed user question.

    Returns:
        Assistant's text response.
    """
    if _model is None:
        return (
            "I'm sorry, the AI service is not configured. "
            "Please set the GOOGLE_API_KEY environment variable."
        )

    try:
        logger.info(f"Sending prompt to Gemini API: '{user_query}'")
        response = _model.generate_content(user_query)
        result = response.text.strip()
        logger.info(f"Gemini API responded: '{result}'")
        return result

    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        return (
            "I'm sorry, I encountered an error processing your request. "
            "Please try again in a moment."
        )
