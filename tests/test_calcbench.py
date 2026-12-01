import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "PMGateAI_APP003_CalcBench_GapClosure_v0_2.zip"


class CalcBenchTests(unittest.TestCase):
    def run_request(self, raw):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "request.json"
            path.write_bytes(raw)
            result = subprocess.run([sys.executable, "-B", str(ROOT / "calcbench.py"),
                                     "calculate", str(path)], capture_output=True, timeout=10)
            self.assertEqual(path.read_bytes(), raw)
            self.assertEqual(result.stderr, b"")
            return result

    def request(self, method, inputs, version="1.0.0-draft"):
        return json.dumps({"schema_version": "0.2.0", "method_version": version,
                           "method": method, "inputs": inputs}).encode()

    def test_full_research_records_and_replay(self):
        if os.environ.get("CALCBENCH_SMOKE_ONLY") == "1":
            self.skipTest("Archive parity disabled for smoke run")
        if not ARCHIVE.is_file():
            self.skipTest("Local research archive required for parity")
        self.assertEqual(hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
                         "ef710ce0b5946940d54b3a3abc877ca16dfa82ca40f17819cc2c76662606678f")
        with zipfile.ZipFile(ARCHIVE) as archive:
            for name in ("reorder-point", "temperature-interval", "mass-yield", "oee",
                         "roi", "payback-blocked"):
                with self.subTest(name=name):
                    raw = archive.read(f"examples/{name}.request.json")
                    result = self.run_request(raw)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout),
                                     json.loads(archive.read(f"fixtures/{name}.result.json")))
                    self.assertEqual(self.run_request(raw).stdout, result.stdout)

    def test_verify_replays_saved_record_and_rejects_edited_result(self):
        request = self.request("units.convert", {"value": "2", "from": "kg", "to": "g"})
        calculated = self.run_request(request)
        self.assertEqual(calculated.returncode, 0)
        record = json.loads(calculated.stdout)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "record.json"
            original = json.dumps(record, indent=2).encode()
            path.write_bytes(original)
            command = [sys.executable, "-B", str(ROOT / "calcbench.py"), "verify", str(path)]
            result = subprocess.check_output(command, timeout=10)
            self.assertEqual(json.loads(result), {"status": "matched", "calculation_status": "success",
                                                  "record_sha256": record["record_sha256"]})
            self.assertEqual(path.read_bytes(), original)
            record["calculation"]["results"]["converted"]["display_decimal"] = "3"
            path.write_text(json.dumps(record), encoding="utf-8")
            rejected = subprocess.run(command, capture_output=True, timeout=10)
            self.assertEqual(rejected.returncode, 2)
            self.assertEqual(json.loads(rejected.stdout), {"error": "RECORD_REPLAY_MISMATCH"})

    def test_method_catalog_matches_calculation_provenance(self):
        command = [sys.executable, "-B", str(ROOT / "calcbench.py"), "methods"]
        catalog = subprocess.check_output(command, timeout=10)
        self.assertEqual(catalog, subprocess.check_output(command, timeout=10))
        data = json.loads(catalog)
        self.assertEqual(data["schema_version"], "0.2.0")
        methods = {entry["method"]: entry for entry in data["methods"]}
        self.assertEqual(set(methods), {
            "units.convert", "inventory.reorder-point.simple", "manufacturing.material-yield.simple",
            "manufacturing.oee.standard-components", "finance.roi.simple",
            "finance.payback.constant-savings",
        })
        entry = methods["units.convert"]
        request = self.request(
            "units.convert", {"value": "2", "from": "kg", "to": "g"},
            version=entry["version"])
        result = self.run_request(request)
        self.assertEqual(result.returncode, 0)
        calculation = json.loads(result.stdout)["calculation"]
        self.assertEqual(set(entry["fields"]), {"value", "from", "to"})
        self.assertEqual(entry["method_digest"], calculation["method_digest"])
        self.assertEqual(entry["version"], calculation["method_version"])
        self.assertEqual([entry["source"]], calculation["source_refs"])

    def test_conversion_legacy_record_hash_preserved(self):
        request = self.request(
            "units.convert", {"value": "2", "from": "kg", "to": "g"})
        result = self.run_request(request)
        self.assertEqual(result.returncode, 0)
        record = json.loads(result.stdout)
        self.assertEqual(record["record_sha256"],
                         "c4f9afdc71359aa4634dcee00fa49bfd70a42eeda9616e47db2ce60e52744db2")
        self.assertEqual(record["calculation"]["source_refs"],
                         ["https://www.nist.gov/pml/owm/si-units-temperature"])

    def test_conversion_versioned_provenance(self):
        source = ("https://www.nist.gov/pml/special-publication-811/"
                  "nist-guide-si-appendix-b-conversion-factors")

        for value, start, target, expected in (
            ("2", "kg", "g", "2000"),
            ("1", "m", "cm", "100"),
            ("1", "day", "h", "24"),
            ("1", "MWh", "kWh", "1000"),
            ("32", "degF", "degC", "0"),
            ("9", "deltaF", "deltaC", "5"),
        ):
            with self.subTest(start=start, target=target):
                inputs = {"value": value, "from": start, "to": target}
                records = []

                for version in ("1.0.0-draft", "1.0.1-draft"):
                    run = self.run_request(
                        self.request("units.convert", inputs, version))
                    self.assertEqual(run.returncode, 0)
                    record = json.loads(run.stdout)
                    records.append(record)

                    with tempfile.TemporaryDirectory() as folder:
                        path = Path(folder) / "record.json"
                        path.write_bytes(run.stdout)
                        verified = subprocess.check_output(
                            [sys.executable, "-B", str(ROOT / "calcbench.py"),
                             "verify", str(path)], timeout=10)
                        self.assertEqual(json.loads(verified)["status"], "matched")
                        self.assertEqual(path.read_bytes(), run.stdout)

                old, new = records
                self.assertEqual(old["calculation"]["results"],
                                 new["calculation"]["results"])
                self.assertEqual(
                    new["calculation"]["results"]["converted"]["display_decimal"],
                    expected)
                self.assertEqual(new["calculation"]["source_refs"], [source])
                self.assertEqual(new["calculation"]["method_version"], "1.0.1-draft")
                self.assertNotEqual(old["record_sha256"], new["record_sha256"])
                self.assertNotEqual(old["calculation"]["method_digest"],
                                    new["calculation"]["method_digest"])

                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / "modified.json"
                    new["calculation"]["source_refs"] = ["incorrect-source"]
                    path.write_text(json.dumps(new), encoding="utf-8")
                    rejected = subprocess.run(
                        [sys.executable, "-B", str(ROOT / "calcbench.py"),
                         "verify", str(path)], capture_output=True, timeout=10)
                    self.assertEqual(rejected.returncode, 2)
                    self.assertEqual(json.loads(rejected.stdout),
                                     {"error": "RECORD_REPLAY_MISMATCH"})

    def test_conversion_version_is_method_specific(self):
        result = self.run_request(
            self.request("inventory.reorder-point.simple", {},
                         version="1.0.1-draft"))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout),
                         {"error": "UNSUPPORTED_VERSION"})

        result = self.run_request(
            self.request("units.convert",
                         {"value": "2", "from": "kg", "to": "g"},
                         version="9.9.9"))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout),
                         {"error": "UNSUPPORTED_VERSION"})

    def test_weekly_normalization_and_exact_ceiling(self):
        inputs = dict(demand="140", demand_time="week", lead="10", lead_time="day",
                      safety_stock="90", demand_unit="item", stock_unit="item",
                      rounding="ceiling", item_scope="test", demand_basis="representative")
        method = "inventory.reorder-point.simple"
        result = self.run_request(self.request(method, inputs))
        self.assertEqual(result.returncode, 0)
        values = json.loads(result.stdout)["calculation"]["results"]
        self.assertEqual(values["demand_during_lead"]["exact"], {"n": "200", "d": "1"})
        self.assertEqual(values["operating"]["exact"], {"n": "290", "d": "1"})
        inputs.update(demand="0.000000001", lead="0.000000001", safety_stock="0")
        result = self.run_request(self.request(method, inputs))
        self.assertEqual(result.returncode, 0)
        values = json.loads(result.stdout)["calculation"]["results"]
        self.assertEqual(values["raw"]["display_decimal"], "0")
        self.assertEqual(values["operating"]["exact"], {"n": "1", "d": "1"})

    def test_mass_yield_units_and_boundary(self):
        for input_mass, output_mass, exact_yield, status, diagnostic in (
            ("100", "92000", {"n": "23", "d": "25"}, "success", []),
            ("100", "101000", {"n": "101", "d": "100"}, "qualified", ["YIELD_ABOVE_INPUT"]),
            ("0", "92000", None, "invalid", ["INVALID_MASS"]),
        ):
            with self.subTest(input_mass=input_mass, output_mass=output_mass):
                request = self.request("manufacturing.material-yield.simple", {
                    "input_mass": input_mass, "output_mass": output_mass, "input_unit": "kg",
                    "output_unit": "g", "basis": "same-process-boundary",
                })
                result = self.run_request(request)
                self.assertEqual(result.returncode, 2 if status == "invalid" else 0)
                calculation = json.loads(result.stdout)["calculation"]
                self.assertEqual(calculation["status"], status)
                self.assertEqual(calculation["diagnostics"], diagnostic)
                if exact_yield is None:
                    self.assertEqual(calculation["results"], {})
                else:
                    self.assertEqual(calculation["results"]["yield"]["exact"], exact_yield)

    def test_oee_blocked_qualified_and_invalid_inputs(self):
        inputs = dict(planned_minutes="90", downtime_minutes="10", ideal_pieces_per_minute="4",
                      total_count="240", good_count="224", time_basis="shift",
                      count_basis="first-pass")
        for changes, status, diagnostic in (
            ({"total_count": "0", "good_count": "0"}, "blocked", "OEE_COMPONENT_UNDEFINED"),
            ({"ideal_pieces_per_minute": "2"}, "qualified", "PERFORMANCE_ABOVE_IDEAL"),
            ({"downtime_minutes": "90"}, "invalid", "PRODUCTION_WITH_ZERO_RUNTIME"),
            ({"total_count": "240.5"}, "invalid", "INVALID_OEE_INPUT"),
        ):
            with self.subTest(changes=changes):
                run = self.run_request(self.request("manufacturing.oee.standard-components",
                                                    {**inputs, **changes}))
                self.assertEqual(run.returncode, 2 if status == "invalid" else 0)
                calculation = json.loads(run.stdout)["calculation"]
                self.assertEqual(calculation["status"], status)
                self.assertEqual(calculation["diagnostics"], [diagnostic])
                if status == "qualified":
                    self.assertGreater(float(calculation["results"]["performance"]["display_decimal"]), 1)
                else:
                    self.assertEqual(calculation["results"], {})

    def test_finance_boundaries(self):
        shared = dict(investment="75", currency="CAD", dollar_basis="real", tax_basis="after_tax")
        roi = ("finance.roi.simple",
               dict(shared, net_horizon_gain="30", gain_currency="CAD", horizon="pilot"))
        payback = ("finance.payback.constant-savings",
                   dict(shared, annual_net_savings="30", savings_currency="CAD",
                        horizon_years="3", savings_basis="constant_annual_net"))
        for (method, inputs), changes, status, diagnostics, key, exact in (
            (roi, {"net_horizon_gain": "-90"}, "success", [], "roi", {"n": "-6", "d": "5"}),
            (roi, {"gain_currency": "USD"}, "invalid", ["CURRENCY_MISMATCH"], None, None),
            (roi, {"investment": "0"}, "invalid", ["NONPOSITIVE_INVESTMENT"], None, None),
            (payback, {"horizon_years": "0"}, "invalid", ["INVALID_HORIZON"], None, None),
            (payback, {"annual_net_savings": "0"}, "blocked", ["NO_POSITIVE_PAYBACK"], None, None),
            (payback, {"horizon_years": "2"},
             "qualified", ["BEYOND_STUDY_HORIZON"], "payback", {"n": "5", "d": "2"}),
            (payback, {"horizon_years": "2.5"},
             "success", [], "payback", {"n": "5", "d": "2"}),
        ):
            with self.subTest(method=method, changes=changes):
                run = self.run_request(self.request(method, {**inputs, **changes}))
                self.assertEqual(run.returncode, 2 if status == "invalid" else 0)
                calculation = json.loads(run.stdout)["calculation"]
                self.assertEqual(calculation["status"], status)
                self.assertEqual(calculation["diagnostics"], diagnostics)
                if key is None:
                    self.assertEqual(calculation["results"], {})
                else:
                    self.assertEqual(calculation["results"][key]["exact"], exact)

    def test_unit_errors(self):
        for source, target, diagnostic in (("lb", "kg", "UNKNOWN_UNIT"),
                                            ("kg", "MWh", "UNIT_DIMENSION_MISMATCH"),
                                            ("degC", "deltaC", "UNIT_DIMENSION_MISMATCH")):
            with self.subTest(source=source, target=target):
                result = self.run_request(self.request("units.convert", {
                    "value": "1", "from": source, "to": target}))
                self.assertEqual(result.returncode, 2)
                calc = json.loads(result.stdout)["calculation"]
                self.assertEqual(calc["diagnostics"], [diagnostic])
                self.assertEqual(calc["results"], {})

    def test_invalid_request_fails_without_calculation(self):
        for raw, error in ((b'{"method":"a","method":"b"}', "DUPLICATE_KEY"),
                           (b" " * 65537, "REQUEST_TOO_LARGE")):
            result = self.run_request(raw)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout), {"error": error})
