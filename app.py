from flask import Flask, request, jsonify, render_template
import sqlite3
import pandas as pd
import joblib
import os

app = Flask(__name__)

# --- CHARGEMENT DU MODÈLE IA ---
try:
    model = joblib.load('fraud_model.pkl')
    model_columns = joblib.load('model_columns.pkl')
    print("✅ Intelligence Artificielle chargée avec succès !")
except Exception as e:
    print(f"❌ Erreur de chargement du modèle : {e}")

def get_db_connection():
    conn = sqlite3.connect('sentinel_bank.db')
    conn.row_factory = sqlite3.Row
    return conn

# --- ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    data = request.get_json()
    
    try:
        conn = get_db_connection()
        query = "SELECT c.pays_residence FROM clients c JOIN comptes co ON c.id_client = co.id_client WHERE co.id_compte = ?"
        client_info = conn.execute(query, (data['id_compte'],)).fetchone()
        conn.close()

        if not client_info:
            return jsonify({"error": "Compte introuvable"}), 404

        # --- LOGIQUE D'ANALYSE (Feature Engineering) ---
        montant_val = float(data['montant'])
        is_foreign = 1 if data['pays'].lower() != client_info['pays_residence'].lower() else 0
        is_night = 1 if int(data['heure']) <= 6 or int(data['heure']) >= 23 else 0
        
        input_dict = {
            'montant': [montant_val],
            'is_foreign': [is_foreign],
            'is_night': [is_night]
        }
        
        for col in model_columns:
            if 'type_transaction_' in col:
                input_dict[col] = [1 if col == f"type_transaction_{data['type']}" else 0]

        df_input = pd.DataFrame(input_dict)[model_columns]

        # --- PRÉDICTION ---
        prediction = model.predict(df_input)[0]
        probability = model.predict_proba(df_input)[0][1]
        score = round(float(probability) * 100, 2)

        # --- GÉNÉRATION DES ALERTES (L'amélioration !) ---
        alertes = []
        if is_foreign:
            alertes.append("🌐 Pays inhabituel détecté")
        if is_night:
            alertes.append("🌙 Transaction nocturne (hors heures normales)")
        if montant_val > 5000:
            alertes.append("💰 Montant anormalement élevé")
        
        return jsonify({
            "status": "success",
            "decision": "FRAUDE" if prediction == 1 else "LÉGITIME",
            "risque_score": score,
            "alertes": alertes,
            "details": {
                "pays_client": client_info['pays_residence'],
                "is_foreign": bool(is_foreign)
            }
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)