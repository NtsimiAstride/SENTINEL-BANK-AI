import sqlite3
import random
from faker import Faker
from datetime import datetime, timedelta

fake = Faker('fr_FR') # On génère des profils francophones

def connect_db(db_name="sentinel_bank.db"):
    """Crée la connexion et les tables si elles n'existent pas."""
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    
    # On reprend ton schéma SQL adapté pour SQLite
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS clients (
            id_client INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            age INTEGER,
            pays_residence TEXT,
            date_creation_compte TEXT
        );

        CREATE TABLE IF NOT EXISTS comptes (
            id_compte INTEGER PRIMARY KEY AUTOINCREMENT,
            id_client INTEGER,
            type_compte TEXT,
            solde REAL,
            FOREIGN KEY(id_client) REFERENCES clients(id_client)
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id_transaction INTEGER PRIMARY KEY AUTOINCREMENT,
            id_compte INTEGER,
            montant REAL,
            date_transaction TEXT,
            pays_transaction TEXT,
            type_transaction TEXT,
            statut_fraude INTEGER, -- 0: OK, 1: Fraude
            FOREIGN KEY(id_compte) REFERENCES comptes(id_compte)
        );
    ''')
    return conn

def generate_users(conn, n=100):
    """Génère n clients et leurs comptes associés."""
    cursor = conn.cursor()
    for _ in range(n):
        # 1. Créer le client
        nom = fake.name()
        age = random.randint(18, 85)
        pays = fake.country()
        date_creation = fake.date_between(start_date='-5y', end_date='today')
        
        cursor.execute("INSERT INTO clients (nom, age, pays_residence, date_creation_compte) VALUES (?, ?, ?, ?)",
                       (nom, age, pays, date_creation))
        id_client = cursor.lastrowid
        
        # 2. Créer un compte pour ce client
        type_c = random.choice(['Courant', 'Épargne', 'Pro'])
        solde_initial = round(random.uniform(500, 50000), 2)
        cursor.execute("INSERT INTO comptes (id_client, type_compte, solde) VALUES (?, ?, ?)",
                       (id_client, type_c, solde_initial))
    conn.commit()
    print(f"✅ {n} clients et comptes créés.")

def generate_transactions(conn, n_per_account=20):
    """Génère des transactions et injecte des modèles de fraude."""
    cursor = conn.cursor()
    cursor.execute("SELECT id_compte, id_client FROM comptes")
    accounts = cursor.fetchall()
    
    total_tx = 0
    for id_compte, id_client in accounts:
        # Récupérer le pays du client pour détecter les anomalies
        cursor.execute("SELECT pays_residence FROM clients WHERE id_client = ?", (id_client,))
        pays_client = cursor.fetchone()[0]

        for _ in range(n_per_account):
            # Paramètres de base
            montant = round(random.uniform(5, 2000), 2)
            date_tx = fake.date_time_between(start_date='-1y', end_date='now').strftime('%Y-%m-%d %H:%M:%S')
            type_tx = random.choice(['Paiement Web', 'Retrait Gab', 'Virement', 'Achat Magasin'])
            pays_tx = pays_client
            fraude = 0
            
            # --- SCÉNARIOS DE FRAUDE (On injecte la logique que l'IA devra trouver) ---
            
            # Scénario 1 : Voyage soudain et gros montant
            if random.random() < 0.02: # 2% de chance de fraude
                pays_tx = fake.country()
                if pays_tx != pays_client:
                    montant = round(random.uniform(3000, 8000), 2)
                    fraude = 1
            
            # Scénario 2 : Transaction de nuit avec un montant précis
            # On simule un robot qui teste des petits montants
            heure = int(date_tx[11:13])
            if (heure < 5) and (montant < 50) and (random.random() < 0.05):
                fraude = 1

            cursor.execute('''INSERT INTO transactions 
                              (id_compte, montant, date_transaction, pays_transaction, type_transaction, statut_fraude) 
                              VALUES (?, ?, ?, ?, ?, ?)''',
                           (id_compte, montant, date_tx, pays_tx, type_tx, fraude))
            total_tx += 1
            
    conn.commit()
    print(f"✅ {total_tx} transactions générées (avec simulation de fraude).")

if __name__ == "__main__":
    db_conn = connect_db()
    generate_users(db_conn, 50) # On crée 50 clients
    generate_transactions(db_conn, 30) # 30 transactions par client (soit 1500 au total)
    db_conn.close()
    print("\n🚀 Base de données 'sentinel_bank.db' prête pour l'étape suivante !")