"""Feature flags - roll out features gradually and target them, deterministically.

Ship code dark, turn it on for 5% of users, then 50%, then everyone - or enable it
only for a plan, a country, or an allowlist. The key property is **stable
bucketing**: a given user is always on the same side of a percentage rollout (via a
hash of the flag + user), so nobody flickers between on and off across requests.
Pure Python, no LaunchDarkly, no dependency.

    from larzflags import FeatureFlags

    flags = FeatureFlags()
    flags.add("new_ui", enabled=True)
    flags.add("beta", percentage=25)                       # 25% of users
    flags.add("pro", rules=[("plan", "eq", "pro")])        # targeting
    flags.add("vip", allow=["u1"], deny=["u2"])

    flags.is_enabled("beta", user="alice")                 # stable per user
    flags.is_enabled("pro", context={"plan": "pro"})       # True
"""

import hashlib

_OPS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "in": lambda a, b: a in b,
    "nin": lambda a, b: a not in b,
    "gt": lambda a, b: a is not None and a > b,
    "lt": lambda a, b: a is not None and a < b,
    "gte": lambda a, b: a is not None and a >= b,
    "lte": lambda a, b: a is not None and a <= b,
    "contains": lambda a, b: b in a if a is not None else False,
}


def _bucket(flag_name, key):
    digest = hashlib.md5(("%s:%s" % (flag_name, key)).encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


class Flag(object):
    def __init__(self, name, enabled=True, percentage=None, rules=None,
                 allow=None, deny=None, variants=None):
        self.name = name
        self.enabled = enabled
        self.percentage = percentage
        self.rules = list(rules or [])
        self.allow = set(allow or ())
        self.deny = set(deny or ())
        self.variants = dict(variants or {})


class FeatureFlags(object):
    def __init__(self):
        self._flags = {}

    def add(self, name, **kwargs):
        """Register a flag. Options: ``enabled`` (bool), ``percentage`` (0-100),
        ``rules`` (list of ``(attribute, op, value)``), ``allow``/``deny`` (user
        id lists), ``variants`` (``{name: weight}``)."""
        self._flags[name] = Flag(name, **kwargs)
        return self

    def set_enabled(self, name, enabled):
        self._flags[name].enabled = enabled

    def set_percentage(self, name, percentage):
        self._flags[name].percentage = percentage

    def _key(self, user, context):
        return str(user if user is not None
                   else (context.get("id") or context.get("user") or "anonymous"))

    def is_enabled(self, name, user=None, context=None):
        """Whether ``name`` is on for this user/context."""
        flag = self._flags.get(name)
        if flag is None:
            return False
        context = context or {}
        if user is not None and user in flag.deny:
            return False
        if user is not None and user in flag.allow:
            return True
        if not flag.enabled:
            return False
        if flag.rules and not self._match_rules(flag.rules, context):
            return False
        if flag.percentage is not None and flag.percentage < 100:
            if _bucket(name, self._key(user, context)) >= flag.percentage:
                return False
        return True

    def _match_rules(self, rules, context):
        for attribute, op, value in rules:
            fn = _OPS.get(op)
            if fn is None:
                raise ValueError("unknown rule operator %r" % op)
            if not fn(context.get(attribute), value):
                return False
        return True

    def variant(self, name, user=None, context=None):
        """Pick a weighted variant deterministically for this user (or None if the
        flag is off / has no variants)."""
        flag = self._flags.get(name)
        if flag is None or not flag.variants:
            return None
        if not self.is_enabled(name, user, context):
            return None
        total = sum(flag.variants.values())
        b = _bucket(name + ":variant", self._key(user, context or {})) / 100.0 * total
        cumulative = 0.0
        for variant, weight in flag.variants.items():
            cumulative += weight
            if b < cumulative:
                return variant
        return list(flag.variants)[-1]

    def all_enabled(self, user=None, context=None):
        """The set of flag names currently on for this user/context."""
        return {name for name in self._flags
                if self.is_enabled(name, user, context)}
