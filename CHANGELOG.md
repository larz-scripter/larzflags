# Changelog

## 0.1.0
First release. Pure Python, zero dependencies.
- FeatureFlags.add with enabled/percentage/rules/allow/deny/variants.
- is_enabled(user/context): deny > allow > enabled > rules (AND) > stable
  percentage bucket (md5(flag+user)%100). all_enabled().
- Targeting operators eq/ne/in/nin/gt/lt/gte/lte/contains.
- variant(): weighted multivariate, deterministic per user. 16 tests.
