from app.core.models import Need

class VictimAgent:
    def __init__(self):
        self.needs = []

    def add_need(self, need_data):
        need = Need(**need_data)
        self.needs.append(need)
        return need

    def get_needs(self):
        return self.needs
