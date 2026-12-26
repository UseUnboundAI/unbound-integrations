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
            for section in ("model_info", "litellm_params"):
                for field, key in (("input", "input_cost_per_token"), ("output", "output_cost_per_token"),
                                   ("cached_input", "cache_read_input_token_cost")):
                    expected = m["pricing"][field]
                    if expected is None:
                        self.assertNotIn(key, row[section])
                    else:
                        price = Decimal(str(row[section][key]))
                        self.assertEqual(price * 1_000_000, Decimal(expected))

    def test_optional_model_metadata(self):
        base = {k: v for k, v in self.models[0].items() if k not in ("family", "effort")}
        for metadata in ({}, {"family": "test-family"}, {"effort": {"levels": ["low", "high"]}},
                         {"family": "gpt", "effort": {"levels": ["high", "xhigh", "max"], "default": "xhigh"}}):
            with self.subTest(metadata=metadata):
                model = {**base, **metadata}
                rows = sync.rows({**self.feed, "data": [model]}, [])
                files = sync.generate(rows)
                self.assertEqual(json.loads(files.pop("models.json")), [model])
                expected = sync.generate([base])
                expected.pop("models.json")
                self.assertEqual(files, expected)

    def test_reject_invalid_model_metadata(self):
        model = self.models[0]
        for edit in ({"family": None}, {"family": "bad family"}, {"effort": None},
                     {"effort": {}}, {"effort": {"levels": "high"}}, {"effort": {"levels": ["low"]}},
                     {"effort": {"levels": ["low", "low"]}}, {"effort": {"levels": ["high", "low"]}},
                     {"effort": {"levels": ["low", "unknown"]}},
                     {"effort": {"levels": ["low", "high"], "default": "max"}},
                     {"effort": {"levels": ["low", "high"], "extra": 1}},
                     {"extra": True}, {"pricing": {**model["pricing"], "cached_input": "invalid"}}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                sync.rows({**self.feed, "data": [{**model, **edit}]}, [])
        with self.assertRaises(ValueError):
            sync.rows({**self.feed, "data": [{k: v for k, v in model.items() if k != "pricing"}]}, [])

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
