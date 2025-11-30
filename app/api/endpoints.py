from flask import Flask, request, jsonify
from app.agents.victim_agent import VictimAgent
from app.agents.resource_agent import ResourceAgent
from app.agents.matching_agent import MatchingAgent
from app.utils.whatsapp_client import WhatsAppClient

app = Flask(__name__)

victim_agent = VictimAgent()
resource_agent = ResourceAgent()
matching_agent = MatchingAgent(victim_agent, resource_agent)
whatsapp_client = WhatsAppClient()

@app.route('/whatsapp/webhook', methods=['POST'])
def whatsapp_webhook():
    data = request.json
    from_number = data.get('from')
    message_body = data.get('body')

    # Simulate receiving a message and adding a need
    # In a real app, you would parse the message to extract the need details
    need_data = {
        "id": f"need_{len(victim_agent.get_needs()) + 1}",
        "name": message_body,
        "quantity": 1,
        "requester_id": from_number
    }
    victim_agent.add_need(need_data)

    whatsapp_client.send_message(from_number, "We have received your request and are looking for resources.")

    return jsonify({"status": "success"}), 200

@app.route('/resources', methods=['POST'])
def add_resource():
    resource_data = request.json
    resource_agent.add_resource(resource_data)
    return jsonify({"status": "success", "resource": resource_data}), 201

@app.route('/match', methods=['POST'])
def match():
    matches = matching_agent.match()
    # In a real app, you would notify the users via WhatsApp
    return jsonify({"status": "success", "matches": matches}), 200
