# Contracts and data

Read the section that matches the operation being changed. Start from the project's actual interfaces and engine version.

## API and job state transitions

Describe the caller-visible state before and after the operation, including the point at which success becomes durable. Distinguish an accepted asynchronous job from completed work. If the caller times out, determine whether retrying can create a second result or whether it can recover the first result.

For an idempotency mechanism, inspect the scope of its key, how concurrent requests acquire it, whether a repeated key with different input is rejected, when the result becomes visible and how expiration interacts with later retries. Verify the effect count as well as the response. A cache entry written after the external action leaves a failure window.

Match validation and error semantics to the documented contract. Exercise lifecycle links such as create, read, modify and delete using identifiers returned by successful operations. Include authorization where it affects object ownership; deeply reviewing an identity system belongs to `security-engineering`.

For queued work, distinguish receipt, processing, acknowledgement and durable completion. Inspect retry and cancellation behavior at those boundaries. A log message that an event was published does not prove that a consumer processed it or that a user saw the result.

## Transactions and concurrent callers

Translate the invariant into a small competing schedule. For example, start two independent operations against the same available resource, pause them at the relevant read or write, then release them and inspect both outcomes. Use actual independent connections and commits. Two operations hidden inside one rolled-back test transaction do not reproduce the same protocol.

Choose the mechanism from the invariant: a database constraint, conditional write, row lock, serializable transaction or an explicit application protocol. Explain why it covers all competing writers. Inspect lock order and timeout behavior where multiple resources are involved. A read followed by a write needs particular attention when another writer can intervene.

The [PostgreSQL isolation reference](https://www.postgresql.org/docs/current/transaction-iso.html) explains why Read Committed statements can see different snapshots, why Repeatable Read can still admit serialization anomalies and why serialization failures require replaying the transaction. Consult the page for the project's installed major version; the current documentation is not an instruction to upgrade.

Keep effects from an aborted attempt from escaping as successful output. Classify retryable errors using the actual engine and driver contract, and bound retries so contention becomes an observable failure rather than an endless loop. Database sequences and nontransactional external actions need their own reasoning; database rollback does not reverse them.

Evidence should identify initial data, connection/session roles, the schedule, isolation setting, commit or error outcomes and final invariant. A race that did not occur in a short uncontrolled loop remains weak evidence.

## Schema and query changes

Trace both an empty installation and an upgrade from representative existing data when either path is in scope. Inspect constraints, defaults, nullability and backfill assumptions against real records. If application versions overlap during deployment, list which reads and writes each version must tolerate at each schema stage.

Determine whether recovery means a compatible code rollback, a corrective migration or restoration of data. Verify the selected route in an isolated environment when required by the task; label an unexecuted recovery plan accordingly.

For a query or index change, use the actual query plan and representative cardinality, parameter distribution and cache state. Include concurrent writes if they affect the outcome. A faster empty-database query does not establish the requested production improvement.

PostgreSQL software and documentation use the [PostgreSQL License](https://github.com/postgres/postgres/blob/93f5e9d405f84079f429c61d1e0f2d7dc5476765/COPYRIGHT). The workflow above is original guidance; engine-specific guarantees remain with the linked versioned documentation.
