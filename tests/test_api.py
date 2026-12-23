import json, shutil, tempfile, unittest
from pathlib import Path
import pandas as pd
from fastapi.testclient import TestClient
from app import main
from src.activate import activate, FILES
from src.data_pipeline import FEATURES, property_age
from src.report import model_hash
from src.model_pipeline import price_drops
from src.monitoring import monitor_report, WINDOW

ROOT = main.ROOT

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.old_log = main.LOG
        main.LOG = Path(cls.tmp.name)
        cls.client = TestClient(main.app)
        cls.valid = dict(neighborhood="NAmes",area_sqft=1400,rooms=6,bedrooms=3,bathrooms=2,property_type="1Fam",
            year_built=1990,garage_cars=2,central_air="Y",fireplaces=1,overall_quality=6)
    @classmethod
    def tearDownClass(cls):
        main.LOG = cls.old_log
        cls.tmp.cleanup()
    def post(self, **changes):
        return self.client.post("/predict", json=self.valid|changes)
    def test_prediction_and_outcome(self):
        r = self.post()
        self.assertEqual(r.status_code,200)
        self.assertGreater(r.json()["estimate"],0)
        self.assertEqual((r.json()["currency"],r.json()["area_unit"],r.json()["warnings"]),("USD","sqft",[]))
        body = {"prediction_id":r.json()["prediction_id"],"actual_usd":200000}
        self.assertEqual(self.client.post("/outcomes",json=body).status_code,200)
        self.assertEqual(self.client.post("/outcomes",json=body).status_code,409)
        self.assertEqual(self.client.post("/outcomes",json=body|{"prediction_id":"nope"}).status_code,404)
    def test_missing(self):
        data = dict(self.valid); del data["area_sqft"]
        self.assertEqual(self.client.post("/predict",json=data).status_code,422)
        self.assertIn("area_sqft",(main.LOG/"rejected.csv").read_text())
    def test_invalid_and_out_of_range(self):
        for changes in [{"area_sqft":-10},{"area_sqft":20000},{"area_sqft":"big"},{"rooms":6.5},{"year_built":2015},
                        {"neighborhood":"Unknown"},{"property_type":"Invalid"},{"bedrooms":15},{"extra":1}]:
            with self.subTest(changes=changes):
                self.assertEqual(self.post(**changes).status_code,422)
    def test_warnings(self):
        self.assertTrue(self.post(area_sqft=200).json()["warnings"])
        self.assertTrue(self.post(neighborhood="Blueste").json()["warnings"])

    def test_age_matches_training_and_api(self):
        self.assertEqual(property_age(1990, 2006), 16)
        for year in [2006, 2010]:
            response = self.post(year_built=1990, valuation_year=year)
            self.assertEqual(response.status_code, 200)
            values = dict(self.valid)
            values.pop("year_built")
            values["age_years"] = property_age(1990, year)
            expected = main.MODEL.predict(pd.DataFrame([values], columns=FEATURES))[0]
            self.assertEqual(response.json()["estimate"], round(float(expected), 2))
            self.assertEqual(response.json()["valuation_year"], year)
        self.assertEqual(self.post(year_built=2009, valuation_year=2006).status_code, 422)

    def test_report_matches_active_model(self):
        report = (ROOT / "reports/final_report.md").read_text(encoding="utf-8")
        self.assertIn(f'Model version: {main.META["version"]}', report)
        self.assertIn(f'Model SHA256: {model_hash(ROOT / "models/pipeline.joblib")}', report)
    def test_price_never_falls_with_area_or_quality(self):
        rows = pd.read_csv(ROOT/"data/processed/test.csv").sample(20,random_state=1)
        self.assertLess(price_drops(main.MODEL,rows,"area_sqft",list(range(300,4001,100))),1)
        self.assertLess(price_drops(main.MODEL,rows,"overall_quality",list(range(1,11))),1)
    def test_home_and_assets(self):
        for path in ["/","/static/house.svg","/static/app.js","/static/style.css"]:
            self.assertEqual(self.client.get(path).status_code,200)

class OpsTests(unittest.TestCase):
    def test_activation_and_rollback_are_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            for v in ["old","new"]:
                folder = Path(d)/"models/versions"/v; folder.mkdir(parents=True)
                for name in FILES: (folder/name).write_text(v)
            for v in ["new","old"]: activate(v,"tester",root=d)
            self.assertEqual((Path(d)/"models/metadata.json").read_text(),"old")
            self.assertEqual(len((Path(d)/"models/approvals.jsonl").read_text().splitlines()),2)
            with self.assertRaises(FileNotFoundError): activate("missing","tester",root=d)
    def test_drift_alerts(self):
        train = pd.read_csv(ROOT/"data/processed/train.csv")
        ref = json.loads((ROOT/"models/reference.json").read_text())
        same = train.sample(2*WINDOW,replace=True,random_state=3).assign(latency_ms=1.0,predicted_usd=1.0)
        self.assertEqual(monitor_report(same,ref)["alerts"],[])
        shifted = same.assign(area_sqft=same.area_sqft*1.3)
        self.assertIn("drift:area_sqft",monitor_report(shifted,ref)["alerts"])
