"""larzflags test suite - pure stdlib unittest, zero dependencies."""

import unittest

from larzflags import FeatureFlags


class TestBoolean(unittest.TestCase):
    def test_on_off(self):
        f = FeatureFlags()
        f.add("a", enabled=True)
        f.add("b", enabled=False)
        self.assertTrue(f.is_enabled("a"))
        self.assertFalse(f.is_enabled("b"))

    def test_unknown_flag_off(self):
        self.assertFalse(FeatureFlags().is_enabled("nope"))

    def test_set_enabled(self):
        f = FeatureFlags()
        f.add("a", enabled=False)
        f.set_enabled("a", True)
        self.assertTrue(f.is_enabled("a"))


class TestAllowDeny(unittest.TestCase):
    def test_allow_overrides_disabled(self):
        f = FeatureFlags()
        f.add("a", enabled=False, allow=["vip"])
        self.assertTrue(f.is_enabled("a", user="vip"))
        self.assertFalse(f.is_enabled("a", user="other"))

    def test_deny_overrides_enabled(self):
        f = FeatureFlags()
        f.add("a", enabled=True, deny=["banned"])
        self.assertFalse(f.is_enabled("a", user="banned"))
        self.assertTrue(f.is_enabled("a", user="ok"))


class TestPercentage(unittest.TestCase):
    def test_deterministic(self):
        f = FeatureFlags()
        f.add("beta", percentage=50)
        first = f.is_enabled("beta", user="alice")
        for _ in range(10):
            self.assertEqual(f.is_enabled("beta", user="alice"), first)

    def test_zero_and_hundred(self):
        f = FeatureFlags()
        f.add("none", percentage=0)
        f.add("all", percentage=100)
        for u in ("a", "b", "c"):
            self.assertFalse(f.is_enabled("none", user=u))
            self.assertTrue(f.is_enabled("all", user=u))

    def test_distribution(self):
        f = FeatureFlags()
        f.add("beta", percentage=30)
        on = sum(1 for i in range(2000) if f.is_enabled("beta", user="user%d" % i))
        self.assertTrue(0.25 < on / 2000.0 < 0.35)     # ~30%


class TestRules(unittest.TestCase):
    def test_eq_rule(self):
        f = FeatureFlags()
        f.add("pro", rules=[("plan", "eq", "pro")])
        self.assertTrue(f.is_enabled("pro", context={"plan": "pro"}))
        self.assertFalse(f.is_enabled("pro", context={"plan": "free"}))

    def test_in_rule(self):
        f = FeatureFlags()
        f.add("eu", rules=[("country", "in", ["DE", "FR"])])
        self.assertTrue(f.is_enabled("eu", context={"country": "FR"}))
        self.assertFalse(f.is_enabled("eu", context={"country": "US"}))

    def test_multiple_rules_and(self):
        f = FeatureFlags()
        f.add("x", rules=[("plan", "eq", "pro"), ("age", "gte", 18)])
        self.assertTrue(f.is_enabled("x", context={"plan": "pro", "age": 20}))
        self.assertFalse(f.is_enabled("x", context={"plan": "pro", "age": 15}))

    def test_rules_plus_percentage(self):
        f = FeatureFlags()
        f.add("x", rules=[("plan", "eq", "pro")], percentage=100)
        self.assertTrue(f.is_enabled("x", context={"plan": "pro"}))
        self.assertFalse(f.is_enabled("x", context={"plan": "free"}))


class TestVariants(unittest.TestCase):
    def test_variant_deterministic(self):
        f = FeatureFlags()
        f.add("exp", variants={"A": 50, "B": 50})
        v = f.variant("exp", user="alice")
        self.assertIn(v, ("A", "B"))
        for _ in range(5):
            self.assertEqual(f.variant("exp", user="alice"), v)

    def test_variant_distribution(self):
        f = FeatureFlags()
        f.add("exp", variants={"A": 80, "B": 20})
        a = sum(1 for i in range(2000)
                if f.variant("exp", user="u%d" % i) == "A")
        self.assertTrue(0.72 < a / 2000.0 < 0.88)     # ~80%

    def test_variant_off_flag(self):
        f = FeatureFlags()
        f.add("exp", enabled=False, variants={"A": 100})
        self.assertIsNone(f.variant("exp", user="x"))


class TestAllEnabled(unittest.TestCase):
    def test_all_enabled(self):
        f = FeatureFlags()
        f.add("a", enabled=True)
        f.add("b", enabled=False)
        f.add("c", enabled=True)
        self.assertEqual(f.all_enabled(), {"a", "c"})


if __name__ == "__main__":
    unittest.main()
