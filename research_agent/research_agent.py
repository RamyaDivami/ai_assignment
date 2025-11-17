# agent_main.py
import asyncio
import logging
from pydantic_ai import Agent
from models import ResearchResult
from log_config import configure_logfire
import logfire
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging + logfire
configure_logfire()
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Get Google API key from environment
google_api_key = os.getenv("GOOGLE_API_KEY")
if not google_api_key:
    raise ValueError("GOOGLE_API_KEY not found in environment variables")

# Set the API key in environment for pydantic-ai to use
os.environ["GOOGLE_API_KEY"] = google_api_key

# --- Create Agent ---
agent = Agent(
    model='google-gla:gemini-2.5-flash',
    system_prompt='You are a helpful research assistant. Answer questions directly and concisely based on your knowledge.'
)

# --- High-level research function ---
async def research_topic(query: str, message_history: list = None) -> tuple[ResearchResult, list]:
    """
    Research a topic and maintain conversation history.
    Returns (ResearchResult, updated_message_history)
    """
    try:
        logfire.info("research start", query=query)
        result = await agent.run(query, message_history=message_history)
        logfire.info("research success", query=query)
        return (
            ResearchResult(query=query, answer=str(result.output)),
            result.all_messages()
        )
    except Exception as e:
        logfire.error("research.error", query=query, error=str(e))
        return (
            ResearchResult(query=query, answer=f"Error: {str(e)}"),
            message_history or []
        )

# --- Main ---
async def main():
    print("=== Research Agent ===")
    print("Enter your research topic (or 'exit' to quit):\n")
    
    message_history = []  # Initialize empty message history
    
    while True:
        topic = input("You: ").strip()
        
        if topic.lower() in ['exit', 'quit', 'bye']:
            print("Goodbye!")
            break
            
        if not topic:
            print("Please enter a valid topic.\n")
            continue
        
        # Get response with message history
        result, message_history = await research_topic(topic, message_history)
        print(f"Agent: {result.answer}")
        print()

if __name__ == "__main__":
    asyncio.run(main())