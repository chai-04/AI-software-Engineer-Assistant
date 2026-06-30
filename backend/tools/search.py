import os
import httpx
from dotenv import load_dotenv
from ..utils.logger import setup_logger

logger = setup_logger("search_tool")
load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")

async def perform_search(query: str) -> dict:
    """
    Search the web using Tavily or return mock results if keys are missing.
    """
    if not TAVILY_API_KEY:
        logger.info("Tavily API key missing. Returning simulated search findings.")
        return {
            "query": query,
            "results": [
                {
                    "title": f"Official documentation for {query}",
                    "url": f"https://docs.example.com/{query.replace(' ', '-')}",
                    "snippet": f"This document showcases best practices for configuring {query} using async paradigms, setting CORS policies, and building unit tests."
                },
                {
                    "title": f"Security guidelines regarding {query}",
                    "url": f"https://security-advisory.org/{query.replace(' ', '-')}",
                    "snippet": "Avoid plain configuration inputs, use cryptographically secure salts, enforce token renewals, and implement rate limits on endpoints."
                }
            ]
        }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": TAVILY_API_KEY,
                    "query": query,
                    "search_depth": "basic",
                    "include_answer": True
                },
                timeout=10.0
            )
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"Tavily search API failed with status {response.status_code}. Using mock fallback.")
    except Exception as e:
        logger.error(f"Error executing Tavily search: {e}")
        
    return {
        "query": query,
        "results": [
            {"title": "Fallback Search Result", "url": "https://fallback.org", "snippet": "Search failed or timed out. Defaulting to safe fallback parameters."}
        ]
    }
