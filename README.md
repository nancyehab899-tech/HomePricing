# Ames Value Studio

An educational house-price project using Ames sales from 2006–2010.
Prices are historical estimates in USD. Area is measured in square feet.

## Run the website

Use Python 3.12. Open PowerShell in this folder and run

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m uvicorn app.main:app --port 8000

Open http://127.0.0.1:8000. The saved model is ready to use.

## Check the project

    python -m unittest tests.test_api -v
    python -m app audit_model

## Read the code

- `app/` contains the API and input fields.
- `app/static/` contains the website, image and fonts.
- `src/data_pipeline.ipynb` prepares and splits the data.
- `src/model_pipeline.ipynb` prepares inputs for the model.
- `src/training.ipynb` compares models using time-based validation.
- `src/monitoring.ipynb` creates monitoring reports.
- `src/activate.ipynb` activates a reviewed model version.
- `models/` holds the saved models and metadata.
- `reports/` holds the results and screenshots.
- The root notebook runs the full data, training and reporting workflow.

## Notebook modules

The application loads the code cells marked with project_runtime metadata in
the notebooks under src/. Example cells are excluded from imports.
Edit an existing tagged cell to change application behavior, then restart
the API or notebook kernel. New runtime cells must carry the same metadata.
The loader lives in app/notebook_runtime.py.

## Retrain and track

Open the notebook from this folder using the same Python environment.
Run All can take a long time and creates a new model candidate and MLflow runs.
Review the results before activating a candidate.

    python -m mlflow ui --backend-store-uri sqlite:///mlflow.db
    python -m app monitoring

The local MLflow database and artifacts are not included. Run the root notebook to create tracking records in your project folder. See `docs/API.md` for API details.
