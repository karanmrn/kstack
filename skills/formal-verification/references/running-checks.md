# Running the checks

Use the project's package manager, locked tool versions, and CI commands. The examples use npm with tools already installed in the project. Substitute the project's spec names and test database.

## Pre-production

| Check | Run it |
| --- | --- |
| Unit, functional, component, acceptance, regression, and smoke | Use `npm exec -- vitest run` for TypeScript units and component tests. Use `npm exec -- playwright test` against the configured Next.js test server for routes, acceptance, and smoke. Exercise async Server Components in the browser. For a regression, confirm the old code fails for the expected reason. |
| UI and usability | Walk the affected task in a browser at the relevant viewport and device settings. Check focus, keyboard use, errors, and loading states. Use axe with Playwright for automated accessibility checks. |
| Static analysis and lint | Run the repo lint script and `npm exec -- tsc --noEmit`. Use existing static analysis rules for the changed boundary. |
| Property-based and fuzz | Run fast-check in Vitest with `fc.assert(fc.property(arbitrary, predicate))`. Assert a round trip, invariant, or reference result. For fuzzing, feed valid and malformed inputs to the real parser and check termination and error behaviour. Preserve failing input, seed, path, and run count. |
| Coverage and mutation | Run `npm exec -- vitest run --coverage` with the configured coverage provider. Read missed branches in changed code. Run `npm exec -- stryker run` with the repo's configuration. Inspect surviving mutants for missing assertions. |
| Contracts and integration | Run the repo's Pact consumer and provider suites, or validate real requests and responses against the committed OpenAPI schema. Include error responses and existing consumers. Run integration tests against a disposable PostgreSQL instance with the deployed major version and extensions. |
| PostgreSQL migration and transaction | Run `psql "$TEST_DATABASE_URL" -v ON_ERROR_STOP=1 -f migration.sql` against a disposable database. Assert the resulting data and SQL constraints. Use two database connections with explicit step barriers for races. Include a rollback, retry, or recovery case as appropriate. |
| Benchmark and performance | Compare runs on identical data and hardware. Use `EXPLAIN (ANALYZE, BUFFERS)` on disposable data for query changes. The command executes the query. Use `pgbench -c 8 -j 2 -T 30 -f workload.sql "$TEST_DATABASE_URL"` for a representative transaction script. Record latency, errors, and work completed. |
| Threat modelling and security tests | List assets, trust boundaries, and abuse cases. Convert them into defensive acceptance tests for denied operations, tenant isolation, and rejected input. Record the scope and findings of any authorised penetration test separately. |

### Model check

- **TLA+ and PlusCal.** Pin the TLA+ tools JAR. For PlusCal, translate with `java -cp tla2tools.jar pcal.trans Model.tla`. Define `INIT` and `NEXT` or `SPECIFICATION` in `Model.cfg`. List the invariants and temporal properties in the same config. Run `java -cp tla2tools.jar tlc2.TLC -config Model.cfg Model.tla`. Review the checked state count and any deadlocks or counterexamples. Record the constants and any constraints that limit exploration. See [TLA+ command-line tools](https://github.com/tlaplus/tlaplus/blob/master/USE.md).
- **Alloy.** Open the model in the pinned Alloy Analyzer. Run a witness and then the assertion with an explicit scope, such as `check UniqueOwner for 4`. Inspect the counterexample or record the exact scope with no counterexample. For temporal checks, also record the step bound or model checker used. See [Alloy 6 documentation](https://alloytools.org/documentation.html).

## Deploy

- Run integration, configuration, and smoke checks against the deployed revision. Check dependencies, effective flags, and schema compatibility.
- For tap compare, compare normalised responses from old and new revisions for matched requests. Account for timestamps and generated IDs.
- For shadowing, send a copy to an isolated candidate and keep the primary response authoritative. Disable writes and external effects on the candidate.
- Run load or soak with `k6 run workload.js` in the approved environment. Set thresholds for latency, errors, and work completed. For soak, run long enough to expose the suspected leak, backlog, or resource limit.

## Release

Use the existing rollout controls. Set the canary cohort, traffic steps, feature flags, observation window, and rollback thresholds in advance. Compare the canary with the baseline on error rate, latency, exceptions, and the changed user outcome. Record the revision and exposure at each step.

## Post release

- Use logs, events, exception tracking, traces, and real user monitoring to follow the changed path. Use profiling and dynamic exploration to investigate unexpected behaviour.
- Use teeing to copy selected traffic for analysis with approved data controls and isolated effects. Use A/B tests for product outcomes with a stated metric and comparison group.
- Run authorised chaos tests with a bounded failure and a recovery criterion. Audit important actions and review on-call incidents against the expected recovery behaviour.

The stage names and verification methods follow Cindy Sridharan's November 2026 testing chart.
