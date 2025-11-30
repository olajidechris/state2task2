from typing import List
from app.core.models import Resource, Need

def match_resources_to_needs(resources: List[Resource], needs: List[Need]):
    matches = []
    available_resources = resources[:]
    for need in needs:
        for resource in available_resources:
            if need.name.lower() in resource.name.lower() and resource.quantity >= need.quantity:
                matches.append({"need": need, "resource": resource})
                # For simplicity, a resource is fully allocated to the first matching need.
                # In a real-world scenario, you'd handle partial allocations.
                available_resources.remove(resource)
                break
    return matches
