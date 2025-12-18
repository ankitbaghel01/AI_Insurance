# chatbot.py
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages  # Import the message reducer
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from typing import List
import time
import os
from dotenv import load_dotenv

load_dotenv()

# System prompt for insurance assistant (optimized for speed)
SYSTEM_PROMPT = """You are an insurance assistant for vehicle insurance and servicing in India.

Key tasks:
- Provide insurance quotes (bike/car/commercial)
- Process renewals and new policies
- Book vehicle servicing
- Check claim status

Guidelines:
- Ask for vehicle make, model, year for quotes
- Request policy number for renewals
- Use ₹ for pricing
- Be brief and helpful
- Use available tools when needed"""

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",  # Using gemini-2.5-flash (20 requests/day on free tier)
    temperature=0.2,  # Reduced for faster, more consistent responses
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    max_output_tokens=512,  # Limit response length for faster responses
    timeout=30  # 30 second timeout
)

@tool
def get_insurance_quote(vehicle_type: str, model: str, year: int, coverage_type: str = "comprehensive"):
    """
    Provide estimated insurance quote for vehicles.

    Args:
        vehicle_type: Type of vehicle (bike, car, commercial)
        model: Vehicle model/make
        year: Manufacturing year
        coverage_type: Type of coverage (comprehensive, third-party, standalone-od)
    """
    # Simulated pricing logic
    base_prices = {
        "bike": {"comprehensive": 3500, "third-party": 1500},
        "car": {"comprehensive": 12000, "third-party": 4500},
        "commercial": {"comprehensive": 25000, "third-party": 8000}
    }

    vehicle_type = vehicle_type.lower()
    coverage_type = coverage_type.lower()

    if vehicle_type not in base_prices:
        return f"Sorry, we don't have pricing for {vehicle_type}. Please specify bike, car, or commercial vehicle."

    # Age-based depreciation
    current_year = 2025
    age = current_year - year
    depreciation_factor = max(0.7, 1 - (age * 0.05))

    if coverage_type == "comprehensive":
        price = int(base_prices[vehicle_type]["comprehensive"] * depreciation_factor)
        return f"""Insurance Quote for {year} {model}:
📋 Coverage: Comprehensive (Own Damage + Third Party)
💰 Estimated Annual Premium: ₹{price:,} - ₹{int(price*1.3):,}
✅ Includes: Theft, Fire, Natural Calamities, Accidents
📞 To proceed with purchase, please provide your contact details."""
    elif coverage_type == "third-party":
        price = base_prices[vehicle_type]["third-party"]
        return f"""Insurance Quote for {year} {model}:
📋 Coverage: Third Party Only (Mandatory)
💰 Fixed Annual Premium: ₹{price:,}
⚠️ Note: Does not cover own vehicle damage
📞 To proceed, please provide your contact details."""
    else:
        return "Please specify coverage type: comprehensive or third-party"

@tool
def renew_insurance_policy(policy_number: str, vehicle_reg: str):
    """
    Initiate insurance policy renewal process.

    Args:
        policy_number: Existing policy number
        vehicle_reg: Vehicle registration number
    """
    return f"""Renewal Process Initiated:
🔖 Policy Number: {policy_number}
🚗 Vehicle: {vehicle_reg}

Next Steps:
1. We'll fetch your existing policy details
2. Calculate renewal premium (usually 5-10% discount for claim-free year)
3. Send you a renewal quote via email
4. You can complete payment online

⏰ Estimated Time: 24 hours
📧 You'll receive an email with renewal details shortly."""

@tool
def book_servicing(vehicle: str, preferred_date: str, service_type: str = "general", location: str = "nearest center"):
    """
    Book vehicle servicing appointment.

    Args:
        vehicle: Vehicle details (make/model)
        preferred_date: Preferred date for servicing
        service_type: Type of service (general, oil-change, repair, inspection)
        location: Preferred service center location
    """
    return f"""Service Appointment Confirmed:
🚗 Vehicle: {vehicle}
📅 Date: {preferred_date}
🔧 Service Type: {service_type.title()}
📍 Location: {location}

What to Expect:
- Free pickup and drop (within 10km)
- Expected duration: 2-4 hours
- Genuine parts with warranty
- Detailed service report

📧 Confirmation email sent with appointment details.
📱 You'll receive an SMS reminder 1 day before."""

@tool
def check_claim_status(claim_number: str):
    """
    Check insurance claim status.

    Args:
        claim_number: Claim reference number
    """
    return f"""Claim Status for {claim_number}:
📊 Status: Under Review
⏳ Processing Stage: Document Verification (Step 2 of 4)
📅 Claim Filed: 15 days ago
💰 Claimed Amount: Being assessed

Next Steps:
1. Survey completion (if required)
2. Final assessment
3. Approval & disbursement

📞 For queries, call our claims helpline: 1800-XXX-XXXX
⏱️ Expected resolution: 5-7 working days"""

tools = [get_insurance_quote, renew_insurance_policy, book_servicing, check_claim_status]
tool_node = ToolNode(tools)
model_with_tools = llm.bind_tools(tools)

class State(TypedDict):
    messages: Annotated[List, add_messages]  # Use add_messages reducer to append, not replace
    user_name: str
    user_email: str
    last_active: float

def chatbot_node(state: State):
    state["last_active"] = time.time()
    result = model_with_tools.invoke(state["messages"])
    return {"messages": [result]}

# Build Graph
graph = StateGraph(State)
graph.add_node("chatbot", chatbot_node)
graph.add_node("tools", tool_node)
graph.add_edge(START, "chatbot")
graph.add_conditional_edges("chatbot", tools_condition)
graph.add_edge("tools", "chatbot")

memory = MemorySaver()
app = graph.compile(checkpointer=memory)