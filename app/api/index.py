"""
Vercel Serverless Function Entry Point
"""
import sys
import os

# Add the parent directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the FastAPI app
from main import app

# Vercel serverless handler
handler = app

# For Vercel compatibility
def handler_vercel(request):
    """Vercel serverless function handler"""
    return app(request.scope, request.receive, request.send)
