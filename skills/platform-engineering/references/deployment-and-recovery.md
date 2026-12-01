# Deployment and recovery

Use the section relevant to the existing delivery system. A managed platform, container host or local service does not need an IaC or GitOps migration to gain useful deployment evidence.

## Establish the delivery boundary

Identify the build inputs, output artifact, configuration source, credentials or identity used by the deployment path, and the target environment. Read the actual pipeline and runtime entry points. Locate mutable tags, unversioned configuration or shared state that would prevent identifying what ran.

Before replacing an instance, identify how traffic or work reaches it and when work is safe to accept. Exercise the affected product operation after readiness. For a worker, use a job that can demonstrate completion and acknowledgement; for a service, inspect its real downstream behavior.

Choose a recovery path that preserves the required data. Application rollback may be incompatible with a schema or data migration. Restoration needs an identified backup, an isolated target and a check of the restored application data when restoration is part of acceptance. Never describe a backup's existence as a completed restore drill.

## OpenTofu where IaC already fits

**Fit and preconditions.** Use the existing OpenTofu project, selected workspace/backend, provider versions and allowed target account. Read its current configuration and state handling. The [plan reference](https://opentofu.org/docs/cli/commands/plan/) is the authority for the installed version's options.

**Action.** Validate the configuration, generate the relevant plan and inspect destructive or replacement operations as well as additions. Keep state locking. Recheck the final plan because an earlier speculative result can become stale as infrastructure changes. Treat targeted planning as an exceptional recovery technique, not proof that the entire configuration converges.

If automation uses `-detailed-exitcode`, handle 0 as a successful empty diff, 2 as successful planned changes and 1 as an error. Preserve the plan identity used by the authorized apply path. Saved plans can contain sensitive configuration or values even when terminal output hides them; store them accordingly.

**Evidence and limits.** Record the workspace, artifact/config revision, reviewed change set and actual apply result, then verify resources and service behavior. A plan does not establish a deployment, and apply success does not establish availability or recovery. OpenTofu source uses [MPL-2.0](https://github.com/opentofu/opentofu/blob/408fcf8c6f1db111a39a37c572a92df1e480efba/LICENSE).

## Argo CD where GitOps already fits

**Fit and preconditions.** Inspect the Application or ApplicationSet, source revision, destination and sync policy. Understand pruning, self-heal, retries and the controller that owns the application's configuration.

**Action.** Bind the reviewed manifest revision to the intended live resources. Inspect both synchronization and health, then exercise the service. When recovering, account for the configured reconciliation policy and the authoritative Git state. An imperative change may be overwritten.

The [automated sync documentation](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/) states that rollback cannot be performed while automated sync is enabled. It also distinguishes standalone applications from ApplicationSet-managed ones: changing the child application's auto-sync setting may have no effect. Determine the correct owner before attempting recovery.

**Evidence and limits.** Preserve the Git revision, live resource/image identities, controller state, observed service result and recovery outcome. A Synced status is not a user-journey result. Argo CD is [Apache-2.0-licensed](https://github.com/argoproj/argo-cd/blob/559db620ab261a327f050a449ef75c71faeb8824/LICENSE). This recipe does not authorize cluster creation, resource pruning or a new GitOps installation.

## Staged releases

Use a canary only when traffic or work can be separated and the available signals support a decision. Select error, latency or completion measures that reflect user impact, and state abort conditions. Shared dependencies can degrade both candidate and control, so also inspect absolute service objectives.

For asynchronous work, the observation window must span meaningful processing. Distinguish application-version signals from host-wide activity. The [Google SRE canary chapter](https://sre.google/workbook/canarying-releases/) explains attribution, monitoring-window and isolation pitfalls. Its example percentages are not universal thresholds; no text from the chapter is bundled here.
