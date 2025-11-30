class WhatsAppClient:
    def send_message(self, to, message):
        print(f"Sending message to {to}: {message}")
        # In a real implementation, this would call the WhatsApp API.
        return True

    def receive_message(self, from_number, message_body):
        print(f"Received message from {from_number}: {message_body}")
        # This would be a webhook endpoint in a real application.
        # For now, we'll simulate receiving a message.
        return {"from": from_number, "body": message_body}
