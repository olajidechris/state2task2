# HelpConnect

HelpConnect is an autonomous agent that assists disaster relief organizations by dynamically matching available, vetted resources (supplies, volunteers, equipment) with verified, immediate needs in a post-disaster or crisis scenario.

## Architecture

The project is a multi-agent system built in Python using Flask for the API. It consists of the following components:

- **Victim Agent**: Handles interactions with people in need, gathering information about their needs.
- **Resource Agent**: Manages the inventory of available resources.
- **Matching Agent**: Matches needs with available resources using a simple algorithm.
- **WhatsApp Client**: Simulates sending and receiving messages via the WhatsApp API.
- **API**: A Flask-based web API that exposes the agent's functionalities.

## Setup

1. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

2. **Run the application:**
   ```
   export PYTHONPATH=.
   flask run --host=0.0.0.0 -p 8080 --app app/api/endpoints:app
   ```
