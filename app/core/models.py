from dataclasses import dataclass
from typing import List, Dict

@dataclass
class User:
    id: str
    name: str
    phone_number: str

@dataclass
class Resource:
    id: str
    name: str
    quantity: int
    owner_id: str

@dataclass
class Need:
    id: str
    name: str
    quantity: int
    requester_id: str
