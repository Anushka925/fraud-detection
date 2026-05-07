from app.services.base_service import BaseService

class FraudService(BaseService):
    def get_basic_analytics(self):
        """Phase 2: Basic Cypher Queries (Q1-Q8)"""
        queries = {
            "top_customers": "MATCH (c:Customer)-[:HAS_ACCOUNT]->(a) RETURN c.name AS name, count(a) AS accounts ORDER BY accounts DESC LIMIT 10",
            "high_value_tx": "MATCH (t:Transaction) WHERE t.amount > 100000 RETURN t.id AS id, t.amount AS amount, t.timestamp AS timestamp LIMIT 10",
            "recent_accounts": "MATCH (a:Account) WHERE a.opened_at > datetime() - duration('P30D') RETURN a.id AS id, a.opened_at AS date LIMIT 10",
            "txn_by_type": "MATCH (a:Account)-[:MADE_TRANSACTION]->(t) RETURN a.type AS type, count(t) AS transactions",
            "multi_account_holders": "MATCH (c:Customer)-[:HAS_ACCOUNT]->(a) WITH c, collect(a.type) AS types WHERE 'Savings' IN types AND 'Current' IN types RETURN c.name AS name LIMIT 10",
            "avg_by_category": "MATCH (t:Transaction)-[:PAID_TO]->(m:Merchant) RETURN m.category AS category, avg(t.amount) AS avg_amount ORDER BY avg_amount DESC",
            "suspended_accounts": "MATCH (a:Account {status: 'suspended'}) RETURN a.id AS id, a.balance AS balance",
            "top_merchants": "MATCH (t:Transaction)-[:PAID_TO]->(m:Merchant) RETURN m.name AS name, sum(t.amount) AS volume ORDER BY volume DESC LIMIT 10"
        }
        
        results = {}
        for key, cypher in queries.items():
            results[key] = self.run_query(cypher)
        return results

    def get_intermediate_analytics(self):
        """Phase 3: Intermediate Cypher (Q1-Q8)"""
        queries = {
            "customer_txn_profile": """
                MATCH (c:Customer)-[:HAS_ACCOUNT]->(a:Account)
                OPTIONAL MATCH (a)-[:MADE_TRANSACTION]->(t)
                WITH c, a, count(t) AS tx_count
                RETURN c.name AS customer, collect({acc: a.id, count: tx_count}) AS account_stats
                LIMIT 10
            """,
            "dormant_accounts": """
                MATCH (a:Account)
                WHERE NOT (a)-[:MADE_TRANSACTION]->()
                RETURN a.id AS id, a.balance AS balance, a.status AS status
                LIMIT 10
            """,
            "txn_classification": """
                MATCH (t:Transaction)
                RETURN t.id AS id, t.amount AS amount,
                CASE 
                    WHEN t.amount < 1000 THEN 'LOW'
                    WHEN t.amount < 50000 THEN 'MEDIUM'
                    ELSE 'HIGH'
                END AS risk_tier
                LIMIT 10
            """,
            "account_device_list": """
                MATCH (a:Account)
                RETURN a.id AS id, 
                [(a)-[:MADE_TRANSACTION]->(t)-[:USED_DEVICE]->(d) | d.id] AS device_ids
                LIMIT 10
            """,
            "account_financial_summary": """
                MATCH (a:Account)-[:MADE_TRANSACTION]->(t)
                RETURN a.id AS account, 
                sum(t.amount) AS total, avg(t.amount) AS average, 
                min(t.amount) AS minimum, max(t.amount) AS maximum
                LIMIT 10
            """,
            "shared_device_flag": """
                MATCH (a1:Account)-[:MADE_TRANSACTION]->(t1)-[:USED_DEVICE]->(d:Device)<-[:USED_DEVICE]-(t2)<-[:MADE_TRANSACTION]-(a2:Account)
                WHERE a1.id <> a2.id AND a2.status = 'suspended'
                RETURN DISTINCT a1.id AS potential_risk_account, d.id AS shared_device_id
                LIMIT 10
            """
        }
        
        results = {}
        for key, cypher in queries.items():
            results[key] = self.run_query(cypher)
        return results

    def get_advanced_fraud_detection(self):
        """Phase 4: Advanced Fraud Detection (Stub for now)"""
        # We will implement these in the next step
        return {"status": "ready", "message": "Advanced detection algorithms ready for Phase 4."}

fraud_service = FraudService()
