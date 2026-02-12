import sqlite3
import pandas as pd
import joblib 
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix

def load_data():
    """Charge les données depuis SQLite et prépare les variables."""
    conn = sqlite3.connect("sentinel_bank.db")
    
    # On récupère les transactions et le pays du client pour comparer
    query = """
    SELECT t.*, c.pays_residence 
    FROM transactions t
    JOIN comptes co ON t.id_compte = co.id_compte
    JOIN clients c ON co.id_client = c.id_client
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    print(f"📊 Données chargées : {len(df)} transactions.")
    return df

def prepare_features(df):
    """Transforme les données en format compréhensible par l'IA."""
    # Création de la variable : Est-ce un pays différent ? (1=Oui, 0=Non)
    df['is_foreign'] = (df['pays_transaction'] != df['pays_residence']).astype(int)
    
    # Extraction de l'heure pour détecter les fraudes de nuit
    df['hour'] = pd.to_datetime(df['date_transaction']).dt.hour
    df['is_night'] = df['hour'].apply(lambda x: 1 if x <= 6 or x >= 23 else 0)
    
    # Transformation du type de transaction en colonnes numériques (One-Hot Encoding)
    df = pd.get_dummies(df, columns=['type_transaction'])
    
    # On définit les colonnes que l'IA va regarder
    # On dynamique les colonnes 'type_transaction' car elles peuvent varier
    type_cols = [col for col in df.columns if 'type_transaction_' in col]
    features = ['montant', 'is_foreign', 'is_night'] + type_cols
    
    X = df[features]
    y = df['statut_fraude']
    
    return X, y, features

def train():
    """Entraîne l'IA et sauvegarde le résultat."""
    df = load_data()
    X, y, feature_names = prepare_features(df)
    
    # Séparation : 80% pour apprendre, 20% pour tester si elle a bien compris
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    print("🤖 Entraînement du modèle Random Forest...")
    # 'balanced' aide l'IA à ne pas ignorer les fraudes (qui sont rares)
    model = RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)
    model.fit(X_train, y_train)
    
    # Test de performance
    y_pred = model.predict(X_test)
    print("\n✅ Rapport d'analyse de l'IA :")
    print(classification_report(y_test, y_pred))
    
    # SAUVEGARDE : On garde le modèle et la liste des colonnes
    joblib.dump(model, 'fraud_model.pkl')
    joblib.dump(feature_names, 'model_columns.pkl')
    print("\n💾 Modèle 'fraud_model.pkl' enregistré avec succès !")

if __name__ == "__main__":
    train()