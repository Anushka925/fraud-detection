import random
import uuid
import threading
from datetime import datetime, timedelta
from faker import Faker
from app.services.base_service import BaseService

fake = Faker('en_IN')

class SeederService(BaseService):
    def run_seeding_background(self, scale=1.0):
        thread = threading.Thread(target=self.seed_data, args=(scale,))
        thread.start()

    def initialize_schema(self):
        self.progress["status"] = "busy"
        self.update_progress(10, "Initializing Schema...")
        
        with self.driver.session(database=self.db) as session:
            # Constraints
            constraints = [
                "CREATE CONSTRAINT customer_id IF NOT EXISTS FOR (c:Customer) REQUIRE c.id IS UNIQUE",
                "CREATE CONSTRAINT account_id IF NOT EXISTS FOR (a:Account) REQUIRE a.id IS UNIQUE",
                "CREATE CONSTRAINT transaction_id IF NOT EXISTS FOR (t:Transaction) REQUIRE t.id IS UNIQUE",
                "CREATE CONSTRAINT merchant_id IF NOT EXISTS FOR (m:Merchant) REQUIRE m.id IS UNIQUE",
                "CREATE CONSTRAINT ip_id IF NOT EXISTS FOR (i:IPAddress) REQUIRE i.address IS UNIQUE",
                "CREATE CONSTRAINT device_id IF NOT EXISTS FOR (d:Device) REQUIRE d.id IS UNIQUE"
            ]
            for c in constraints:
                session.run(c)
            
            self.update_progress(50, "Schema: Constraints Created.")

            # Indexes
            indexes = [
                "CREATE INDEX trans_timestamp IF NOT EXISTS FOR (t:Transaction) ON (t.timestamp)",
                "CREATE INDEX trans_amount IF NOT EXISTS FOR (t:Transaction) ON (t.amount)",
                "CREATE INDEX account_status IF NOT EXISTS FOR (a:Account) ON (a.status)",
                "CREATE INDEX customer_name IF NOT EXISTS FOR (c:Customer) ON (c.name)"
            ]
            for i in indexes:
                session.run(i)
        
        self.update_progress(100, "Schema Setup Complete.")
        self.progress["status"] = "idle"
        return {"status": "success", "message": "Schema initialized successfully"}

    def clear_database(self):
        self.update_progress(5, "Clearing existing data...")
        with self.driver.session(database=self.db) as session:
            while True:
                result = session.run("MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) as deleted")
                if result.single()["deleted"] == 0:
                    break

    def seed_data(self, scale=1.0):
        self.progress["status"] = "busy"
        batch_size = 5000
        self.stats = {"customers": 0, "accounts": 0, "transactions": 0, "merchants": 0, "devices": 0, "ips": 0}
        
        try:
            with self.driver.session(database=self.db) as session:
                # 1. Merchants (50,000 Target)
                target_merch = int(50000 * scale)
                current_merch = session.run("MATCH (m:Merchant) RETURN count(m) as c").single()["c"]
                self.stats["merchants"] = current_merch
                
                if current_merch < target_merch:
                    self.update_progress(5, "Generating/Merging Merchants...", self.stats)
                    num_to_gen = target_merch - current_merch
                    merchants = [{"id": str(uuid.uuid4())[:18], "name": fake.company(), "category": random.choice(['Retail', 'Food', 'Travel', 'Entertainment'])} for _ in range(num_to_gen)]
                    session.run("UNWIND $batch AS m MERGE (n:Merchant {id: m.id}) ON CREATE SET n += m", batch=merchants)
                    self.stats["merchants"] = session.run("MATCH (m:Merchant) RETURN count(m) as c").single()["c"]

                # 2. IP Addresses (500,000 Target)
                target_ip = int(500000 * scale)
                current_ip = session.run("MATCH (i:IPAddress) RETURN count(i) as c").single()["c"]
                self.stats["ips"] = current_ip
                
                if current_ip < target_ip:
                    self.update_progress(10, "Generating/Merging IP Addresses...", self.stats)
                    to_gen = target_ip - current_ip
                    for i in range(0, to_gen, 10000):
                        ips = [{"address": fake.ipv4(), "is_vpn": random.choice([True, False, False, False])} for _ in range(min(10000, to_gen - i))]
                        session.run("UNWIND $batch AS ip MERGE (n:IPAddress {address: ip.address}) ON CREATE SET n += ip", batch=ips)
                        self.update_progress(10 + int(5 * (i/to_gen)), f"IPs: {i}/{to_gen}")
                    self.stats["ips"] = session.run("MATCH (i:IPAddress) RETURN count(i) as c").single()["c"]

                # 3. Devices (800,000 Target)
                target_dev = int(800000 * scale)
                current_dev = session.run("MATCH (d:Device) RETURN count(d) as c").single()["c"]
                self.stats["devices"] = current_dev
                
                if current_dev < target_dev:
                    self.update_progress(15, "Generating/Merging Devices...", self.stats)
                    to_gen = target_dev - current_dev
                    for i in range(0, to_gen, 10000):
                        devices = [{"id": str(uuid.uuid4())[:18], "type": random.choice(['Mobile', 'Desktop', 'Tablet']), "os": random.choice(['iOS', 'Android', 'Windows', 'MacOS'])} for _ in range(min(10000, to_gen - i))]
                        session.run("UNWIND $batch AS d MERGE (n:Device {id: d.id}) ON CREATE SET n += d", batch=devices)
                        self.update_progress(15 + int(5 * (i/to_gen)), f"Devices: {i}/{to_gen}")
                    self.stats["devices"] = session.run("MATCH (d:Device) RETURN count(d) as c").single()["c"]

                # 4. Customers (5,000,000 Target)
                target_cust = int(5000000 * scale)
                current_cust = session.run("MATCH (c:Customer) RETURN count(c) as c").single()["c"]
                self.stats["customers"] = current_cust
                
                if current_cust < target_cust:
                    self.update_progress(20, "Generating Customers...", self.stats)
                    to_gen = target_cust - current_cust
                    for i in range(0, to_gen, batch_size):
                        chunk = [{"id": str(uuid.uuid4())[:18], "name": fake.name(), "email": fake.email(), "phone": fake.phone_number()} for _ in range(min(batch_size, to_gen - i))]
                        session.run("UNWIND $batch AS c MERGE (n:Customer {id: c.id}) ON CREATE SET n += c", batch=chunk)
                        self.update_progress(20 + int(10 * (i/to_gen)), f"Customers: {i}/{to_gen}")
                    self.stats["customers"] = session.run("MATCH (c:Customer) RETURN count(c) as c").single()["c"]

                # 5. Accounts (6,500,000 Target)
                target_acc = int(6500000 * scale)
                current_acc = session.run("MATCH (a:Account) RETURN count(a) as c").single()["c"]
                self.stats["accounts"] = current_acc
                
                if current_acc < target_acc:
                    self.update_progress(40, "Generating Accounts...", self.stats)
                    to_gen = target_acc - current_acc
                    cust_ids = [r['id'] for r in session.run("MATCH (c:Customer) RETURN c.id AS id LIMIT 10000")]
                    for i in range(0, to_gen, batch_size):
                        chunk = [{"id": str(uuid.uuid4())[:18], "cid": random.choice(cust_ids), "bal": round(random.uniform(100, 1000000), 2)} for _ in range(min(batch_size, to_gen - i))]
                        session.run("""
                            UNWIND $batch AS a
                            MERGE (acc:Account {id: a.id})
                            ON CREATE SET acc.balance = a.bal, acc.status = 'Active'
                            WITH acc, a MATCH (c:Customer {id: a.cid})
                            MERGE (c)-[:HAS_ACCOUNT]->(acc)
                        """, batch=chunk)
                        self.update_progress(40 + int(10 * (i/to_gen)), f"Accounts: {i}/{to_gen}")
                    self.stats["accounts"] = session.run("MATCH (a:Account) RETURN count(a) as c").single()["c"]

                # 6. Fraud Scenarios
                self.update_progress(60, "Planting Fraud Scenarios...", self.stats)
                self._plant_fraud_rings(session)
                self._plant_money_mule_chains(session)
                self._plant_account_takeovers(session)
                self._plant_velocity_fraud(session)
                self._plant_round_trip_transfers(session)
                self._plant_structuring(session)
                self._plant_ip_clusters(session)
                self._plant_dormant_spikes(session)

                # 7. Transactions
                self.update_progress(80, "Generating Transactions...", self.stats)
                target_txn = int(5000000 * scale)
                current_txn = session.run("MATCH (t:Transaction) RETURN count(t) as c").single()["c"]
                if current_txn < target_txn:
                    acc_ids = [r['id'] for r in session.run("MATCH (a:Account) RETURN a.id AS id LIMIT 20000")]
                    merch_ids = [r['id'] for r in session.run("MATCH (m:Merchant) RETURN m.id AS id LIMIT 5000")]
                    dev_ids = [r['id'] for r in session.run("MATCH (d:Device) RETURN d.id AS id LIMIT 5000")]
                    ip_addrs = [r['address'] for r in session.run("MATCH (i:IPAddress) RETURN i.address AS address LIMIT 5000")]
                    
                    to_gen = target_txn - current_txn
                    for i in range(0, to_gen, batch_size):
                        chunk = [{
                            "id": str(uuid.uuid4())[:18], "src": random.choice(acc_ids), "target": random.choice(merch_ids),
                            "amt": round(random.uniform(10, 5000), 2), "ts": (datetime.now() - timedelta(days=random.randint(0, 365))).isoformat(),
                            "dev": random.choice(dev_ids), "ip": random.choice(ip_addrs)
                        } for _ in range(min(batch_size, to_gen - i))]
                        session.run("""
                            UNWIND $batch AS t
                            MATCH (s:Account {id: t.src}), (m:Merchant {id: t.target}), (d:Device {id: t.dev}), (ip:IPAddress {address: t.ip})
                            MERGE (txn:Transaction {id: t.id})
                            ON CREATE SET txn.amount = t.amt, txn.timestamp = t.ts
                            MERGE (s)-[:MADE_TRANSACTION]->(txn)
                            MERGE (txn)-[:PAID_TO]->(m)
                            MERGE (txn)-[:USED_DEVICE]->(d)
                            MERGE (txn)-[:FROM_IP]->(ip)
                        """, batch=chunk)
                        self.update_progress(80 + int(20 * (i/to_gen)), f"Transactions: {i}/{to_gen}")
                
                self.stats["transactions"] = session.run("MATCH (t:Transaction) RETURN count(t) as c").single()["c"]
                self.update_progress(100, "Seeding Complete", self.stats)

        except Exception as e:
            self.update_progress(0, f"Seeding Error: {str(e)}")
        finally:
            self.progress["status"] = "idle"

    # Scenario Helper Methods
    def _plant_fraud_rings(self, session):
        for _ in range(20):
            ring_id = str(uuid.uuid4())[:8]
            phone = fake.phone_number()
            email_domain = fake.domain_name()
            device_id = str(uuid.uuid4())[:18]
            session.run("MERGE (d:Device {id: $id})", id=device_id)
            for i in range(random.randint(5, 10)):
                cust_id = f"RING_{ring_id}_{i}"
                acc_id = f"ACC_RING_{ring_id}_{i}"
                session.run("""
                    MERGE (c:Customer {id: $cid}) SET c.phone = $phone, c.email = $email, c.name = $name
                    MERGE (a:Account {id: $aid}) SET a.balance = 50000, a.status = 'Active'
                    MERGE (c)-[:HAS_ACCOUNT]->(a)
                """, cid=cust_id, phone=phone, email=f"user{i}@{email_domain}", name=fake.name(), aid=acc_id)

    def _plant_money_mule_chains(self, session):
        for c in range(15):
            chain_id = f"MULE_{c}"
            prev_acc = None
            start_time = datetime.now()
            for i in range(5):
                curr_acc = f"{chain_id}_STEP_{i}"
                session.run("MERGE (a:Account {id: $id}) SET a.status = 'Active', a.balance = 100000", id=curr_acc)
                if prev_acc:
                    tx_id = f"TX_{chain_id}_{i}"
                    tx_time = (start_time + timedelta(minutes=i*10)).isoformat()
                    session.run("""
                        MATCH (src:Account {id: $src}), (dst:Account {id: $dst})
                        MERGE (t:Transaction {id: $tid}) SET t.amount = 9000, t.timestamp = $ts
                        MERGE (src)-[:MADE_TRANSACTION]->(t)
                        MERGE (t)-[:TRANSFER_TO]->(dst)
                    """, src=prev_acc, dst=curr_acc, tid=tx_id, ts=tx_time)
                prev_acc = curr_acc

    def _plant_account_takeovers(self, session):
        for i in range(10):
            dev_id = f"ATO_DEV_{i}"
            session.run("MERGE (d:Device {id: $id})", id=dev_id)
            for a_idx in range(5):
                acc_id = f"VIC_{i}_{a_idx}"
                session.run("MERGE (a:Account {id: $id}) SET a.balance = 10000", id=acc_id)
                tx_id = f"TX_ATO_{i}_{a_idx}"
                session.run("""
                    MATCH (a:Account {id: $aid}), (d:Device {id: $did})
                    MERGE (t:Transaction {id: $tid}) SET t.amount = 999, t.timestamp = $ts
                    MERGE (a)-[:MADE_TRANSACTION]->(t)
                    MERGE (t)-[:USED_DEVICE]->(d)
                """, aid=acc_id, did=dev_id, tid=tx_id, ts=datetime.now().isoformat())

    def _plant_velocity_fraud(self, session):
        for i in range(25):
            acc_id = f"VELOCITY_{i}"
            session.run("MERGE (a:Account {id: $id}) SET a.balance = 500000", id=acc_id)
            start_time = datetime.now()
            for t_idx in range(55):
                tx_id = f"TX_VEL_{i}_{t_idx}"
                tx_time = (start_time + timedelta(seconds=t_idx*20)).isoformat()
                session.run("""
                    MATCH (a:Account {id: $aid})
                    MERGE (t:Transaction {id: $tid}) SET t.amount = 100, t.timestamp = $ts
                    MERGE (a)-[:MADE_TRANSACTION]->(t)
                """, aid=acc_id, tid=tx_id, ts=tx_time)

    def _plant_round_trip_transfers(self, session):
        for i in range(30):
            loop_id = f"LOOP_{i}"
            session.run("MERGE (a:Account {id: $id}) SET a.balance=10000", id=f"{loop_id}_A")
            session.run("MERGE (b:Account {id: $id}) SET b.balance=10000", id=f"{loop_id}_B")
            session.run("MERGE (c:Account {id: $id}) SET c.balance=10000", id=f"{loop_id}_C")
            path = [(f"{loop_id}_A", f"{loop_id}_B"), (f"{loop_id}_B", f"{loop_id}_C"), (f"{loop_id}_C", f"{loop_id}_A")]
            for idx, (src, dst) in enumerate(path):
                tx_id = f"TX_LOOP_{i}_{idx}"
                session.run("""
                    MATCH (s:Account {id: $src}), (d:Account {id: $dst})
                    MERGE (t:Transaction {id: $tid}) SET t.amount = 500, t.timestamp = $ts
                    MERGE (s)-[:MADE_TRANSACTION]->(t)
                    MERGE (t)-[:TRANSFER_TO]->(d)
                """, src=src, dst=dst, tid=tx_id, ts=datetime.now().isoformat())

    def _plant_structuring(self, session):
        for i in range(500):
            acc_id = f"SMURF_{i}"
            session.run("MERGE (a:Account {id: $id}) SET a.balance = 1000000", id=acc_id)
            for t_idx in range(6):
                tx_id = f"TX_SMURF_{i}_{t_idx}"
                amt = random.randint(48000, 49990)
                session.run("""
                    MATCH (a:Account {id: $aid})
                    MERGE (t:Transaction {id: $tid}) SET t.amount = $amt, t.timestamp = $ts
                    MERGE (a)-[:MADE_TRANSACTION]->(t)
                """, aid=acc_id, tid=tx_id, amt=amt, ts=datetime.now().isoformat())

    def _plant_ip_clusters(self, session):
        for i in range(50):
            ip_addr = f"10.0.{i}.1"
            session.run("MERGE (ip:IPAddress {address: $addr}) SET ip.is_vpn = true", addr=ip_addr)
            for a_idx in range(12):
                acc_id = f"IP_CLUST_{i}_{a_idx}"
                session.run("MERGE (a:Account {id: $id})", id=acc_id)
                tx_id = f"TX_IP_{i}_{a_idx}"
                session.run("""
                    MATCH (a:Account {id: $aid}), (ip:IPAddress {address: $ipaddr})
                    MERGE (t:Transaction {id: $tid}) SET t.amount = 50, t.timestamp = $ts
                    MERGE (a)-[:MADE_TRANSACTION]->(t)
                    MERGE (t)-[:FROM_IP]->(ip)
                """, aid=acc_id, ipaddr=ip_addr, tid=tx_id, ts=datetime.now().isoformat())

    def _plant_dormant_spikes(self, session):
        for i in range(200):
            acc_id = f"DORMANT_{i}"
            old_ts = (datetime.now() - timedelta(days=200)).isoformat()
            new_ts = datetime.now().isoformat()
            session.run("MERGE (a:Account {id: $id}) SET a.balance = 1000000", id=acc_id)
            session.run("""
                MATCH (a:Account {id: $aid})
                MERGE (t:Transaction {id: $tid}) SET t.amount = 10, t.timestamp = $ts
                MERGE (a)-[:MADE_TRANSACTION]->(t)
            """, aid=acc_id, tid=f"TX_OLD_{i}", ts=old_ts)
            session.run("""
                MATCH (a:Account {id: $aid})
                MERGE (t:Transaction {id: $tid}) SET t.amount = 800000, t.timestamp = $ts
                MERGE (a)-[:MADE_TRANSACTION]->(t)
            """, aid=acc_id, tid=f"TX_SPIKE_{i}", ts=new_ts)

seeder_service = SeederService()
