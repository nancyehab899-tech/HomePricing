# API and reproducibility guide
## Setup (Python 3.12)
Windows: `py -3.12 -m venv .venv` then `.venv\\Scripts\\activate`
Linux/macOS: `python3.12 -m venv .venv` then `source .venv/bin/activate`

    pip install -r requirements.txt
    python -m uvicorn app.main:app --port 8000
Open http://127.0.0.1:8000 (interactive schema at /docs). The saved model is included, so training is not needed for the demo.

## POST /predict
    {"neighborhood":"NAmes","area_sqft":1400,"rooms":6,"bedrooms":3,"bathrooms":2,"property_type":"1Fam",
     "year_built":1990,"valuation_year":2006,"garage_cars":2,"central_air":"Y","fireplaces":1,"overall_quality":6}

Age is valuation_year minus year_built. Training uses the sale year for this calculation.
The default valuation year is 2010. Prices pool 2006-2010 sales without a yearly adjustment.
Returns estimate, currency, area_unit, model_version, price_basis_year, warnings, disclaimer and prediction_id.
Invalid or missing fields return 422.

## POST /outcomes
    {"prediction_id":"...","actual_usd":200000}
404 for an unknown prediction, 409 if already recorded.

## Other commands
    python -m unittest tests.test_api -v
    python -m app monitoring
    python -m app activate --version V --approve --approver NAME
    python -m mlflow ui --backend-store-uri sqlite:///mlflow.db
MLflow records are created on your machine when the notebook runs.

## Reproduce
Open RealEstate_Price_Prediction.ipynb with this environment and run all cells (about 10 minutes or more).
