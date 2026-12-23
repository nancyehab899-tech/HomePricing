from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import json
import os
import time

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.schemas import PropertyInput, Outcome
from src.data_pipeline import FEATURES, REFERENCE_YEAR, property_age
from src.monitoring import append_record

ROOT = Path(__file__).resolve().parents[1]
META = json.loads((ROOT / "models/metadata.json").read_text(encoding="utf-8"))
MODEL = joblib.load(ROOT / "models/pipeline.joblib")
LOG = Path(os.environ.get("REAL_ESTATE_LOG_DIR", str(ROOT / "reports/live")))
MIN_NEIGHBORHOOD_SALES = 30

app = FastAPI(title="Ames Home Estimate")
app.mount("/static", StaticFiles(directory=ROOT / "app/static"), name="static")


def now():
    return datetime.now(timezone.utc).isoformat()


@app.exception_handler(RequestValidationError)
async def log_rejected(request: Request, exc: RequestValidationError):
    if request.url.path == "/predict":
        errors = exc.errors()
        missing = [str(e["loc"][-1]) for e in errors if e["type"] == "missing"]
        invalid = [str(e["loc"][-1]) for e in errors if e["type"] != "missing"]
        append_record(LOG, "rejected.csv", {
            "utc": now(),
            "missing_fields": ";".join(missing),
            "invalid_fields": ";".join(invalid),
        })
    return await request_validation_exception_handler(request, exc)


def warnings_for(values):
    notes = []
    for column, (low, high) in META["training_ranges"].items():
        if not low <= values[column] <= high:
            notes.append(
                f"{column} = {values[column]:g} is outside the training range "
                f"{low:g}-{high:g}; the estimate is unreliable."
            )
    count = META["neighborhood_counts"][values["neighborhood"]]
    if count < MIN_NEIGHBORHOOD_SALES:
        notes.append(
            f"Only {count} training sales in {values['neighborhood']}; "
            "treat this estimate with extra caution."
        )
    return notes


@app.get("/")
def home():
    return FileResponse(ROOT / "app/static/index.html")


@app.get("/metadata")
def metadata():
    return META


@app.post("/predict")
def predict(item: PropertyInput):
    values = item.model_dump()
    if values["neighborhood"] not in META["neighborhoods"]:
        append_record(LOG, "rejected.csv", {
            "utc": now(), "missing_fields": "", "invalid_fields": "neighborhood",
        })
        raise HTTPException(status_code=422, detail="Choose a supported Ames neighborhood.")

    valuation_year = values.pop("valuation_year")
    values["age_years"] = property_age(values.pop("year_built"), valuation_year)
    start = time.perf_counter()
    price = float(MODEL.predict(pd.DataFrame([values], columns=FEATURES))[0])
    latency = (time.perf_counter() - start) * 1000
    prediction_id = str(uuid4())

    append_record(LOG, "predictions.csv", {
        "prediction_id": prediction_id,
        "utc": now(),
        "model_version": META["version"],
        **{key: values[key] for key in FEATURES},
        "predicted_usd": price,
        "latency_ms": latency,
    })
    return {
        "prediction_id": prediction_id,
        "estimate": round(price, 2),
        "currency": "USD",
        "area_unit": "sqft",
        "model_version": META["version"],
        "price_basis_year": REFERENCE_YEAR,
        "valuation_year": valuation_year,
        "warnings": warnings_for(values),
        "disclaimer": "Historical estimate, not a formal valuation or today's transaction price.",
    }


@app.post("/outcomes")
def outcome(item: Outcome):
    predictions = LOG / "predictions.csv"
    if not predictions.exists():
        raise HTTPException(status_code=404, detail="Prediction not found")
    ids = pd.read_csv(predictions, dtype={"prediction_id": str}).prediction_id
    if item.prediction_id not in set(ids):
        raise HTTPException(status_code=404, detail="Prediction not found")

    outcomes = LOG / "outcomes.csv"
    if outcomes.exists():
        recorded = pd.read_csv(outcomes, dtype={"prediction_id": str}).prediction_id
        if item.prediction_id in set(recorded):
            raise HTTPException(status_code=409, detail="Outcome already recorded")
    append_record(LOG, "outcomes.csv", {
        "prediction_id": item.prediction_id, "actual_usd": item.actual_usd, "utc": now(),
    })
    return {"recorded": True}
