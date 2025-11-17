"""
Main entry point for the application.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from fasthtml.common import *
from starlette.responses import FileResponse
from ui import create_ui

# Load environment variables from .env file
load_dotenv()

# Configure FastHTML app
app, rt = fast_app()

# Store messages in memory (in production, use a database)
# Each message is a dict with 'text' and 'role' (user or assistant)
messages = []

# Store cards in memory (in production, use a database)
# Each card is a dict with 'id', 'content', and 'color'
cards = []

@rt('/')
def get():
    return create_ui(messages, cards)

@rt('/static/{fname:path}')
def static(fname: str):
    return FileResponse(f'static/{fname}')

@rt('/submit')
async def post(product: str = ""):
    if product and product.strip():
        # Lazy import GPT service only when needed
        from gpt_service import get_gpt_response
        
        # Add user message
        messages.append({"text": product, "role": "user"})
        
        # Get Gemini response with current cards and conversation history for context
        gemini_response = await get_gpt_response(product, cards, messages)
        
        # Process the response (can be dict or list)
        operations = gemini_response if isinstance(gemini_response, list) else [gemini_response]
        
        assistant_message = ""
        for operation in operations:
            action = operation.get("action", "none")
            card_id = operation.get("card_id", "")
            content = operation.get("content", "")
            # Agent must provide color and text_color - no defaults
            color = operation.get("color")
            text_color = operation.get("text_color")
            count = operation.get("count", 1)
            
            # Perform card operations
            if action == "add":
                # Validate that agent provided all required fields
                if not color or not text_color:
                    assistant_message += f"Error: Missing colors for {content}. "
                    continue
                
                # Check if card already exists
                existing_card = next((card for card in cards if card["id"].lower() == card_id.lower()), None)
                
                if existing_card:
                    # Card exists - increment count
                    existing_card["count"] = existing_card.get("count", 1) + count
                    assistant_message += f"Added {count} more {content}. Total: {existing_card['count']}. "
                else:
                    # Add new card with agent-decided colors
                    cards.append({
                        "id": card_id,
                        "content": content,
                        "color": color,
                        "text_color": text_color,
                        "count": count
                    })
                    assistant_message += f"Added {count} {content}. "
            elif action == "update":
                # Update existing card
                for card in cards:
                    if card["id"].lower() == card_id.lower():
                        if content:
                            card["content"] = content
                        if color:
                            card["color"] = color
                        if text_color:
                            card["text_color"] = text_color
                        if "count" in operation:
                            card["count"] = operation["count"]
                        assistant_message += f"Updated {card.get('content', card_id)}. "
                        break
            elif action == "delete":
                # Find the card by index to safely remove
                card_to_delete = None
                card_index = None
                
                for idx, card in enumerate(cards):
                    if card["id"].lower() == card_id.lower():
                        card_to_delete = card
                        card_index = idx
                        break
                
                if card_to_delete:
                    current_count = card_to_delete.get("count", 1)
                    delete_count = operation.get("count")
                    
                    if delete_count is None or delete_count >= current_count:
                        # Delete entire card
                        cards.pop(card_index)
                        assistant_message += f"Deleted all {card_to_delete['content']}. "
                    else:
                        # Decrement count
                        card_to_delete["count"] = current_count - delete_count
                        assistant_message += f"Removed {delete_count} {card_to_delete['content']}. Remaining: {card_to_delete['count']}. "
                else:
                    assistant_message += f"Card '{card_id}' not found. "
        
        # Use message from response if available, otherwise use constructed message
        if not isinstance(gemini_response, list) and gemini_response.get("message"):
            assistant_message = gemini_response.get("message")
        
        # Add assistant message
        if assistant_message:
            messages.append({"text": assistant_message.strip(), "role": "assistant"})
    
    # Return updated UI content for HTMX
    return create_ui(messages, cards)

if __name__ == "__main__":
    serve()
