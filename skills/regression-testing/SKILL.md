---
name: regression-testing
description: >
  Comprehensive regression testing skill for AI coding agents. Use when planning,
  designing, executing, or analyzing regression test suites. Triggers include:
  "run regression tests", "check for regressions", "regression suite", "validate
  no breakage after changes", "regression strategy", "post-release verification",
  "smoke + regression", "full regression cycle", or any request to ensure existing
  functionality still works after code changes. Also triggers when the user says
  things like "make sure nothing broke", "test the impact of this change", or
  "verify backward compatibility".
version: "1.0.0"
trust_tier: 2
source: "Based on proffesor-for-testing/agentic-qe regression-testing skill"
---

# Regression Testing Skill

## Purpose

This skill guides AI agents to plan, design, execute, and report on regression
test suites. It ensures that new code changes do not break existing functionality,
using a risk-weighted, context-driven approach aligned with the Agentic QE (AQE)
framework.

---

## When to Use This Skill

- After any code change (feature, bug fix, refactor, dependency update)
- Before and after deployments to staging or production
- When validating that a bug fix didn't introduce new issues
- For release readiness checks (smoke + regression)
- When asked to "check for regressions", "verify nothing broke", or "validate backward compatibility"
- When building or maintaining a regression test suite

---

## Core Principles

1. **Risk-Weighted Coverage** — Focus regression effort on high-risk areas first:
   - Code paths touched by recent changes
   - Business-critical flows (auth, payments, data integrity)
   - Areas with a history of defects
   - Integration points and shared utilities

2. **Layered Regression Strategy**
   - **Smoke Regression** (5–10 mins): Core happy paths only — run on every commit
   - **Impact Regression** (15–30 mins): Tests related to changed modules — run on PRs
   - **Full Regression** (1–4 hrs): Complete suite — run before releases

3. **Test Stability First** — Flaky tests degrade trust. Before running regression:
   - Quarantine known flaky tests
   - Ensure deterministic test data and environment state
   - Use explicit waits, not `sleep()`

4. **Shift-Left + Shift-Right** — Regression is not just pre-release:
   - Run lightweight regression in CI (shift-left)
   - Monitor production with synthetic tests (shift-right)

---

## Step-by-Step Regression Process

### Step 1 — Understand the Change Scope

Before selecting tests, answer:
- What files/modules were changed?
- What are the downstream dependencies?
- What user flows could be affected?

```
// Prompt the agent to perform change impact analysis:
"Analyze git diff and identify all affected modules, their callers,
and the user-facing flows they belong to."
```

### Step 2 — Select Regression Tests

Use risk-weighted selection:

| Priority | Test Type | Trigger |
|----------|-----------|---------|
| P0 | Smoke tests for changed modules | Always |
| P1 | Integration tests for changed dependencies | Changed APIs/DBs |
| P2 | E2E tests for affected user flows | UI/Flow changes |
| P3 | Full suite | Release gate |

### Step 3 — Prepare the Environment

- Reset test data to a known baseline
- Validate environment health (DB connections, external services)
- Confirm feature flags match the target environment

### Step 4 — Execute Regression Tests

Run in this order for fast feedback:
1. Unit tests for changed modules
2. Integration tests for changed APIs/services
3. E2E smoke tests for affected flows
4. Full regression if release gate

```bash
# Example: Playwright smoke regression
npx playwright test --grep @smoke --reporter=html

# Example: Jest impact regression
jest --testPathPattern="src/changed-module" --coverage
```

### Step 5 — Analyze Results

For each failure:
- **Is it a real regression?** (New failure caused by the change)
- **Is it a pre-existing flake?** (Already quarantined/known)
- **Is it an environment issue?** (Infra, data, config)

Classify failures before escalating. Only block deployment on confirmed regressions.

### Step 6 — Report

Generate a regression report with:
- Total tests: passed / failed / skipped / flaky
- Coverage delta vs. baseline
- New failures (with root cause classification)
- Risk assessment: safe to deploy? / needs fix?

---

## Regression Test Design Patterns

### Pattern 1: Change-Based Regression
```
For each changed function/module:
  - Test its direct behavior (unit)
  - Test its integration with callers (integration)
  - Test the user flow it belongs to (E2E smoke)
```

### Pattern 2: Boundary Regression
Always re-test boundary conditions near changed code:
- Empty inputs, null values, max/min limits
- Error states and recovery paths
- Concurrent access patterns (if applicable)

### Pattern 3: Happy Path + Critical Negatives
For each user flow in scope:
- 1x happy path (full flow succeeds)
- 2–3x critical negative paths (auth failure, invalid data, timeout)

### Pattern 4: Contract Regression (API Changes)
When an API changes:
- Verify all existing consumers still get valid responses
- Run contract tests against all registered consumers
- Check backward compatibility (no removed required fields)

---

## Anti-Patterns to Avoid

- ❌ Running the full suite on every commit (too slow → ignored)
- ❌ Treating all test failures as blockers without triage
- ❌ Skipping regression "just this once" due to time pressure
- ❌ Maintaining a regression suite with >5% flake rate
- ❌ No tagging strategy (`@smoke`, `@regression`, `@impact`) — makes selection impossible
- ❌ Testing only happy paths in regression

---

## Output Format

When this skill is used, produce a structured regression plan and/or report:

```markdown
## Regression Scope
- Changed modules: [list]
- Affected flows: [list]
- Regression tier: Smoke / Impact / Full

## Test Selection
- Total selected: N tests
- P0 (smoke): N
- P1 (integration): N
- P2 (E2E): N

## Results
| Status | Count |
|--------|-------|
| Passed | N |
| Failed | N |
| Skipped | N |
| Flaky | N |

## Failures
- [test name]: [root cause] — [Regression / Pre-existing / Environment]

## Deployment Recommendation
✅ Safe to deploy / ⚠️ Fix required before deploy
Risk level: Low / Medium / High
```

---

## Integration with AQE Agents

This skill is designed to work alongside:
- **qe-regression-analyzer** — Root cause analysis for regression failures
- **qe-coverage-specialist** — Identify coverage gaps in the regression suite
- **qe-flaky-hunter** — Detect and quarantine unstable tests before regression runs
- **qe-quality-gate** — Apply go/no-go decision after regression results

---

## References

- [Agentic QE Fleet](https://github.com/proffesor-for-testing/agentic-qe)
- [Risk-Based Testing](https://context-driven-testing.com)
- [ISTQB Regression Testing Guidelines](https://www.istqb.org)
