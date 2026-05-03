# AutoSAR/app/main.py
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
import uuid
import xgboost as xgb
import numpy as np
from app.agents import graph_agent, compliance_agent, reporter_agent

app = FastAPI(title="AutoSAR API")

# In-memory storage
report_store = {}

# Load trained model
model = xgb.XGBClassifier()
model.load_model("models/aml_model.json")

# Input schema
class Transaction(BaseModel):
    step: int
    type: int
    amount: float
    oldbalanceOrg: float
    newbalanceOrig: float
    oldbalanceDest: float
    newbalanceDest: float


# 🔥 Background SAR Generation
def generate_sar_background(case_id: str, transaction: dict, fraud_prob: float):
    try:
        graph      = graph_agent(transaction)
        compliance = compliance_agent(transaction)
        sar = reporter_agent(graph, compliance, fraud_prob)  # ✅ transaction passed

        report_store[case_id] = {
            "status": "COMPLETED",
            "sar_report": sar
        }
    except Exception as e:
        report_store[case_id] = {
            "status": "FAILED",
            "error": str(e)
        }


# 🔹 Analyze Transaction
@app.post("/analyze_transaction")
async def analyze_transaction(tx: Transaction, background_tasks: BackgroundTasks):
    features = np.array([[
        tx.step,
        tx.type,
        tx.amount,
        tx.oldbalanceOrg,
        tx.newbalanceOrig,
        tx.oldbalanceDest,
        tx.newbalanceDest
    ]])

    fraud_prob = model.predict_proba(features)[0][1]
    case_id = str(uuid.uuid4())

    print(f"[AutoSAR] Case: {case_id} | Fraud Probability: {fraud_prob:.4f}")

    if fraud_prob > 0.85:
        report_store[case_id] = {"status": "PROCESSING"}
        background_tasks.add_task(
            generate_sar_background,
            case_id,
            tx.dict(),
            float(fraud_prob)
        )
        return {
            "case_id": case_id,
            "fraud_probability": float(fraud_prob),
            "status": "FLAGGED",
            "report_status": "PROCESSING"
        }

    return {
        "fraud_probability": float(fraud_prob),
        "status": "CLEARED"
    }


# 🔹 Get SAR Report
@app.get("/report_status/{case_id}")
async def get_report(case_id: str):
    return report_store.get(case_id, {"status": "NOT_FOUND"})


# 🔹 Health Check
@app.get("/health")
async def health():
    return {"status": "running"}