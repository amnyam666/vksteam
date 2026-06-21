from dataclasses import dataclass, asdict
from typing import List, Optional
import json

@dataclass
class GameInfo:
    app_id: int
    name: str
    price: str
    metacritic: str
    description: str
    genres: List[str]
    developers: List[str]
    publishers: List[str]
    release_date: str
    store_url: str        # обязательно
    requirements: str
    header_image: Optional[str] = None

    def to_dict(self):
        d = asdict(self)
        d['genres'] = json.dumps(d['genres'])
        d['developers'] = json.dumps(d['developers'])
        d['publishers'] = json.dumps(d['publishers'])
        return d

    @classmethod
    def from_dict(cls, data):
        data['genres'] = json.loads(data['genres'])
        data['developers'] = json.loads(data['developers'])
        data['publishers'] = json.loads(data['publishers'])
        return cls(**data)