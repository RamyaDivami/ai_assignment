# models.py
from pydantic import BaseModel

class ResearchResult(BaseModel):
    query: str
    answer: str