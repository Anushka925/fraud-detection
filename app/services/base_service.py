from neo4j import GraphDatabase
from app.core.config import settings

class BaseService:
    def __init__(self):
        print(f"DEBUG: Connecting to Neo4j at {settings.NEO4J_URI} as user {settings.NEO4J_USER}")
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI, 
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        self.db = settings.NEO4J_DATABASE
        self.progress = {
            "status": "idle",
            "percentage": 0,
            "message": "Waiting...",
            "stats": {}
        }

    def close(self):
        self.driver.close()

    def update_progress(self, percentage, message, stats=None):
        self.progress["percentage"] = percentage
        self.progress["message"] = message
        if stats:
            self.progress["stats"] = stats

    def run_query(self, query, params=None):
        with self.driver.session(database=self.db) as session:
            result = session.run(query, params or {})
            return [dict(record) for record in result]
