from flask import Flask, request, jsonify
from flask_cors import CORS
import joblib
import pandas as pd
import numpy as np
import os
import requests # Make sure this is imported

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)

# CORS configuration
CORS(app, resources={r"/*": {"origins": "*"}})


# ------------------------
# Load Fabric Recommendation Model & Data
# ------------------------
MODEL_FABRIC_PATH = os.path.join(BASE_DIR, "ml_models", "fabric_model.pkl")
LE_INDUSTRY_PATH = os.path.join(BASE_DIR, "ml_models", "le_industry.pkl")
LE_DESIGN_PATH = os.path.join(BASE_DIR, "ml_models", "le_design.pkl")
LE_FABRIC_PATH = os.path.join(BASE_DIR, "ml_models", "le_fabric.pkl")
CSV_PATH = os.path.join(BASE_DIR, "ml_models", "fabric_dataset_large.csv")

try:
    df = pd.read_csv(CSV_PATH)
    UNIQUE_INDUSTRIES = sorted(df['industry'].unique().tolist())
    UNIQUE_DESIGNS = sorted(df['design'].unique().tolist())
    
    model_fabric = joblib.load(MODEL_FABRIC_PATH)
    le_industry = joblib.load(LE_INDUSTRY_PATH)
    le_design = joblib.load(LE_DESIGN_PATH)
    le_fabric = joblib.load(LE_FABRIC_PATH)
    print("✅ Fabric models and options loaded successfully.")
except Exception as e:
    print(f"❌ Error loading fabric models: {e}")
    df = None
    model_fabric, le_industry, le_design, le_fabric = None, None, None, None
    UNIQUE_INDUSTRIES, UNIQUE_DESIGNS = [], []

# ------------------------
# Load Order Routing Model
# ------------------------
MODEL_ROUTING_PATH = os.path.join(BASE_DIR, "ml_models", "routing_model.pkl")
LE_ROUTING_PATH = os.path.join(BASE_DIR, "ml_models", "le_routing.pkl")
LE_FEATURES_PATH = os.path.join(BASE_DIR, "ml_models", "le_features.pkl")

try:
    routing_model = joblib.load(MODEL_ROUTING_PATH)
    le_routing = joblib.load(LE_ROUTING_PATH)
    le_features = joblib.load(LE_FEATURES_PATH)
    print("✅ Routing models loaded successfully.")
except Exception as e:
    print(f"❌ Error loading routing models: {e}")
    routing_model, le_routing, le_features = None, None, None

# ------------------------
# Load Subcontractor Data (This is now a fallback)
# ------------------------
SUBCONTRACTOR_DATA_PATH = os.path.join(BASE_DIR, "ml_models", "subcontractor_data.csv")
try:
    subcontractor_data = pd.read_csv(SUBCONTRACTOR_DATA_PATH)
    print("✅ Subcontractor data loaded successfully.")
except Exception as e:
    print(f"❌ Error loading subcontractor data: {e}")
    subcontractor_data = None


# ------------------------
# API Endpoint for Form Dropdowns
# ------------------------
@app.route("/get-form-options", methods=["GET"])
def get_form_options():
    if df is None:
        return jsonify({"error": "Dataset not loaded"}), 500
    
    return jsonify({
        "industries": UNIQUE_INDUSTRIES,
        "designs": UNIQUE_DESIGNS
    })

# ------------------------
# API Endpoint for Fabric Prediction
# ------------------------
@app.route("/predict-fabric", methods=["POST"])
def predict_fabric():
    if not model_fabric:
        return jsonify({"error": "Fabric models not loaded"}), 500
    try:
        data = request.get_json()
        industry = data.get("industry", "").strip()
        design = data.get("design", "").strip()
        if not industry or not design:
            return jsonify({"error": "Industry and design must be provided"}), 400
        industry_enc = le_industry.transform([industry])[0]
        design_enc = le_design.transform([design])[0]
        pred_enc = model_fabric.predict([[industry_enc, design_enc]])[0]
        fabric = le_fabric.inverse_transform([pred_enc])[0]
        reason_row = df[(df['industry'] == industry) & (df['design'] == design) & (df['fabric'] == fabric)]
        reason = reason_row['reason'].values[0] if not reason_row.empty else "Recommended by AI model."
        return jsonify({"fabricRecommendation": fabric, "fabricReason": reason})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ------------------------
# API Endpoint for Routing Prediction
# ------------------------
@app.route("/predict-routing", methods=["POST"])
def predict_routing():
    if not routing_model:
        return jsonify({"error": "Routing models not loaded"}), 500
    try:
        data = request.get_json()
        urgency = data.get("urgency")
        staff_availability = data.get("staff_availability")
        machine_availability = data.get("machine_availability")
        required_machine_type = data.get("required_machine_type")
        if not all([urgency, staff_availability, machine_availability, required_machine_type]):
            return jsonify({"error": "Missing one or more required fields"}), 400
        input_data = pd.DataFrame([{'urgency': urgency, 'staff_availability': staff_availability, 'machine_availability': machine_availability, 'required_machine_type': required_machine_type}])
        for col in ['urgency', 'required_machine_type']:
            if col in le_features:
                if input_data[col].iloc[0] not in le_features[col].classes_:
                    le_features[col].classes_ = np.append(le_features[col].classes_, input_data[col].iloc[0])
                input_data[col] = le_features[col].transform(input_data[col])
        prediction_encoded = routing_model.predict(input_data)[0]
        prediction = le_routing.inverse_transform([prediction_encoded])[0]
        return jsonify({"routingDecision": prediction})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -----------------------------------------------------------
# ✅ UPDATED ENDPOINT: Predicts the best subcontractor with weighted scoring
# -----------------------------------------------------------
@app.route("/predict-subcontractor", methods=["POST"])
def predict_subcontractor():
    try:
        # 1. Get order details from the request
        data = request.get_json()
        required_machine = data.get("required_machine_type")
        order_quantity = data.get("order_quantity")
        urgency = data.get("urgency", "Medium")

        if not required_machine or not order_quantity:
            return jsonify({"error": "Missing required machine type or order quantity"}), 400

        # 2. Fetch all available subcontractors from your Node.js API
        node_api_url = "http://localhost:5000/api/subcontractors"
        response = requests.get(node_api_url)
        response.raise_for_status()
        subcontractors = response.json()

        # 3. Filter for subcontractors who have the required machine
        suitable_subcontractors = [
            sub for sub in subcontractors 
            if required_machine in sub.get("machine_types", [])
        ]

        if not suitable_subcontractors:
            return jsonify({"best_subcontractor": {"name": "No suitable subcontractor found"}})

        # 4. Define weights based on urgency
        if urgency == "High":
            cost_weight = 0.4
            distance_weight = 0.6
        else:
            cost_weight = 0.7
            distance_weight = 0.3

        # 5. Score each suitable subcontractor
        best_subcontractor = None
        lowest_score = float('inf')

        for sub in suitable_subcontractors:
            total_cost = sub.get("cost_per_unit", 0) * order_quantity
            distance = sub.get("distance_km", 0)
            
            # Simple normalization to balance the scores
            normalized_cost = total_cost / (order_quantity * 500) if order_quantity else 0
            normalized_distance = distance / 100

            total_score = (normalized_cost * cost_weight) + (normalized_distance * distance_weight)

            if total_score < lowest_score:
                lowest_score = total_score
                best_subcontractor = sub

        return jsonify({"best_subcontractor": best_subcontractor})

    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Could not connect to the Node.js API: {e}"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5001, debug=True)
