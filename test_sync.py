import json
import unittest
from decimal import Decimal
import sync


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.models = json.loads((sync.ROOT / "models.json").read_text(encoding="utf8"))
        self.feed = dict(schema=1, currency="USD", unit="per_1m_tokens", data=self.models[:])

    def test_prices_and_keys(self):
        config = json.loads(sync.generate(self.models)["litellm.yaml"])
        self.assertEqual(len(config["model_list"]), len(self.models))
        for m, row in zip(self.models, config["model_list"]):
            self.assertEqual(row["model_name"], "unbound/" + m["id"])
            self.assertEqual(row["litellm_params"]["api_key"], "os.environ/UNBOUND_API_KEY")
            for field in ("input", "output"):
                price = Decimal(str(row["model_info"][field + "_cost_per_token"]))
                self.assertEqual(price * 1_000_000, Decimal(m["pricing"][field]))

    def test_gaps_and_confirmed_retirement(self):
        missing = self.feed["data"].pop()
        self.assertEqual(sync.rows(self.feed, self.models), self.models)
        self.feed["retired"] = [missing["id"]]
        self.assertEqual(sync.rows(self.feed, self.models), self.feed["data"])

    def test_invalid_data_preserves_catalog(self):
        for edit in ({"currency": "EUR"}, {"data": []}, {"data": self.models * 2},
                     {"data": self.models[:1]}, {"unit": "per_token"}):
            with self.assertRaises(ValueError):
                sync.rows({**self.feed, **edit}, self.models)
