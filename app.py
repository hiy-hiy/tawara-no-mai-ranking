import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, firestore

# --- Firebaseの初期化（環境変数から読み込むように変更） ---

# Render上で設定する環境変数の名前
key_env_var = 'FIREBASE_CREDENTIALS_JSON' 

if key_env_var in os.environ:
    # Renderの本番環境：環境変数からJSON文字列を読み込む
    key_json_str = os.environ.get(key_env_var)
    key_dict = json.loads(key_json_str)
    cred = credentials.Certificate(key_dict)
else:
    # ローカル開発環境：今まで通りファイルから読み込む
    key_path = 'tawara-no-mai-ranking-firebase-adminsdk-fbsvc-aa70a6bd3c.json'
    cred = credentials.Certificate(key_path)

firebase_admin.initialize_app(cred)
db = firestore.client()


# --- Flaskアプリの作成 ---
app = Flask(__name__)
CORS(app)

# --- APIの窓口（エンドポイント）を定義 ---

@app.route('/')
def hello_world():
    return "Hello! This is the Ranking API Server."

# ランキングを取得するための窓口
@app.route('/get_ranking', methods=['GET'])
def get_ranking():
    try:
        query = db.collection('scores').order_by('score', direction=firestore.Query.DESCENDING).limit(10) # 上位10件
        docs = query.stream()

        ranking = []
        rank = 1
        for doc in docs:
            player_data = doc.to_dict()
            ranking.append({
                "rank": rank,
                "score": player_data.get("score")
            })
            rank += 1
        
        return jsonify(ranking)

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# スコアを送信するための窓口
@app.route('/submit_score', methods=['POST'])
def submit_score():
    try:
        data = request.get_json()
        score = data.get('score')

        if score is None:
            return jsonify({"status": "error", "message": "Missing score"}), 400

        doc_ref = db.collection('scores').add({
            'score': score,
            'timestamp': firestore.SERVER_TIMESTAMP
        })
        
        return jsonify({
            "status": "success", 
            "message": f"Score of {score} successfully added.",
            "doc_id": doc_ref[1].id
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# --- サーバーの起動 ---
if __name__ == '__main__':
    app.run(debug=True)