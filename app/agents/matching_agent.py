from app.core.matching import match_resources_to_needs

class MatchingAgent:
    def __init__(self, victim_agent, resource_agent):
        self.victim_agent = victim_agent
        self.resource_agent = resource_agent

    def match(self):
        needs = self.victim_agent.get_needs()
        resources = self.resource_agent.get_resources()
        return match_resources_to_needs(resources, needs)
