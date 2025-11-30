from app.core.models import Resource

class ResourceAgent:
    def __init__(self):
        self.resources = []

    def add_resource(self, resource_data):
        resource = Resource(**resource_data)
        self.resources.append(resource)
        return resource

    def get_resources(self):
        return self.resources
