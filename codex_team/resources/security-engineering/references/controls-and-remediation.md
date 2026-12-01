# Controls and remediation

Choose controls from the affected behavior and plausible caller capabilities. Preserve the user's requested scope and the project's existing security model.

## Turn the boundary into a falsifiable case

Locate entry points, trusted enforcement, stored authority and external effects. Identify which inputs come from a caller, a database, a signed assertion or another service, and verify how the code establishes that trust. A familiar function name is not evidence that validation happened; follow its implementation.

Express an attacker scenario with concrete prerequisites and an expected unauthorized effect. For example, a valid low-privilege account changes an object identifier and reaches another account's update path. Determine whether the route, service layer, query and field mapping all enforce the required restriction. A visible UI restriction does not establish server enforcement.

For a workflow, test whether the same actor can skip, repeat or reorder a relevant step. For a token or secret change, follow issuance, validation, storage, renewal/revocation and use only as far as the task needs. Do not include real credentials in a reproducer.

## Use standards to clarify expected controls

The [OWASP ASVS 5.0.0 source](https://github.com/OWASP/ASVS/tree/v5.0.0) provides versioned requirements. Useful anchors for this scope include:

- `v5.0.0-8.2.1`, `v5.0.0-8.2.2` and `v5.0.0-8.2.3`: function, data-item and field permissions.
- `v5.0.0-8.3.1`: enforcement at a trusted service boundary.
- `v5.0.0-2.3.1`: required business-flow sequence.
- `v5.0.0-13.3.1` and `v5.0.0-13.3.2`: secret management and restricted access.

Resolve the exact version-qualified requirement in the [published CSV](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv). Record what is applicable, what evidence supports it and what remains untested. Do not silently adopt a higher assurance level or describe selected controls as full compliance.

ASVS content is CC-BY-SA-4.0. These instructions are original synthesis; preserve the upstream attribution and applicable license when reusing its requirement text or other licensed material.

## Validate exploitability and remediation

Use a bounded case that reaches the suspected enforcement point with valid surrounding setup. Capture the caller's authority, object ownership or state, request/sequence and resulting effect. Distinguish a setup error, expected rejection, observed unauthorized result and source-supported but unexecuted hypothesis.

A repair should close the path at the owning boundary and preserve legitimate access. Verify a negative case against the baseline and candidate, plus a relevant authorized case. When the weakness has several entry points, inspect whether the fix covers shared callers or only one route. Search for variants after a concrete root cause is known.

For differential work, inspect history when a removed check, altered permission or validation change may reintroduce a prior defect. Follow affected callers to understand concrete exposure. The [Trail of Bits differential-review method](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/plugins/differential-review/skills/differential-review/SKILL.md) informs this approach; its CC-BY-SA-4.0 text, host-specific agent dispatch and universal report mandates are not imported.

## Make the conclusion reviewable

For each material finding, give location and revision, prerequisites, reachable path, effect, observed or inferred evidence, confidence and a proportionate remediation. Explain uncertainty where reachability, deployment configuration or external behavior is unknown.

Keep scanner candidates separate from confirmed findings. Missing source access or an unavailable environment narrows the claim; it does not prove safety or vulnerability. Reuse the existing review and verification record rather than requiring another report format or a new approval gate.
