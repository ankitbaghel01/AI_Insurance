# main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from chatbot import app as langgraph_app
from otp_utils import send_otp, verify_otp
from langchain_core.messages import HumanMessage
import hashlib
import time
from functools import lru_cache

api = FastAPI(title="Insurance Chatbot API")

# Simple in-memory cache for common queries (expires after 1 hour)
response_cache = {}
CACHE_TTL = 3600  # 1 hour in seconds

def get_cache_key(message: str) -> str:
    """Generate cache key from message"""
    return hashlib.md5(message.lower().strip().encode()).hexdigest()

def get_cached_response(message: str):
    """Get cached response if available and not expired"""
    cache_key = get_cache_key(message)
    if cache_key in response_cache:
        cached_data = response_cache[cache_key]
        if time.time() - cached_data["timestamp"] < CACHE_TTL:
            return cached_data["response"]
        else:
            # Expired, remove it
            del response_cache[cache_key]
    return None

def cache_response(message: str, response: str):
    """Cache a response"""
    cache_key = get_cache_key(message)
    response_cache[cache_key] = {
        "response": response,
        "timestamp": time.time()
    }
    # Keep cache size manageable (max 1000 entries)
    if len(response_cache) > 1000:
        # Remove oldest entries
        sorted_keys = sorted(response_cache.items(), key=lambda x: x[1]["timestamp"])
        for key, _ in sorted_keys[:100]:  # Remove oldest 100
            del response_cache[key]

class OTPRequest(BaseModel):
    name: str
    email: str

class OTPVerify(BaseModel):
    email: str
    otp: str

class ChatMessage(BaseModel):
    thread_id: str
    message: str

@api.post("/send-otp")
async def send_otp_endpoint(req: OTPRequest):
    try:
        send_otp(req.email, req.name)
        return {"message": "OTP sent to your email"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api.post("/verify-otp")
async def verify_otp_endpoint(req: OTPVerify):
    result = verify_otp(req.email, req.otp)
    if result["verified"]:
        return result
    raise HTTPException(status_code=400, detail=result.get("error"))

@api.get("/cache/stats")
async def cache_stats():
    """Get cache statistics"""
    return {
        "cached_responses": len(response_cache),
        "cache_ttl_seconds": CACHE_TTL,
        "max_cache_size": 1000
    }

@api.delete("/cache/clear")
async def clear_cache():
    """Clear the response cache"""
    global response_cache
    count = len(response_cache)
    response_cache = {}
    return {"message": f"Cache cleared. Removed {count} entries."}

@api.post("/chat")
async def chat_endpoint(req: ChatMessage):
    try:
        # Validate input
        if not req.message or not req.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")

        if not req.thread_id or not req.thread_id.strip():
            raise HTTPException(status_code=400, detail="Thread ID is required")

        # Check cache for common queries (only for simple queries, not conversations)
        message_normalized = req.message.strip().lower()
        is_simple_query = len(message_normalized.split()) < 15  # Simple queries only

        if is_simple_query:
            cached = get_cached_response(req.message)
            if cached:
                return {"response": cached, "cached": True}

        config = {"configurable": {"thread_id": req.thread_id}}
        result = langgraph_app.invoke(
            {"messages": [HumanMessage(content=req.message.strip())]},
            config
        )

        # Get last AI message
        from langchain_core.messages import AIMessage
        ai_msgs = [m for m in result["messages"] if isinstance(m, AIMessage)]

        if not ai_msgs:
            return {"response": "I apologize, but I couldn't generate a response. Please try again."}

        # Extract clean text content from the message
        last_msg = ai_msgs[-1]

        # Handle different content formats
        if isinstance(last_msg.content, str):
            response = last_msg.content
        elif isinstance(last_msg.content, list):
            # Extract text from content blocks
            response = ""
            for block in last_msg.content:
                if isinstance(block, dict) and block.get("type") == "text":
                    response += block.get("text", "")
                elif isinstance(block, str):
                    response += block
        else:
            response = str(last_msg.content)

        # Ensure we have a valid response
        response = response.strip()
        if not response:
            response = "I apologize, but I couldn't generate a proper response. Please rephrase your question."

        # Cache simple queries for faster future responses
        if is_simple_query:
            cache_response(req.message, response)

        return {"response": response, "cached": False}

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()

        # Check if it's a quota/rate limit error
        error_str = str(e).lower()
        if "429" in error_str or "quota" in error_str or "resource_exhausted" in error_str:
            raise HTTPException(
                status_code=429,
                detail="Our AI service is temporarily at capacity. Please try again in a few moments. If this persists, contact support."
            )
        elif "timeout" in error_str:
            raise HTTPException(
                status_code=504,
                detail="The request took too long to process. Please try again with a simpler query."
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="An error occurred while processing your request. Please try again."
            )