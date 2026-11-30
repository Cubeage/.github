# Agent Instructions - Cubeage GitHub Infrastructure

Use the AnyAgents Workspace Instructions, Workspace skills, and
`org:standards/registry` for group policy. For CI and dependency policy,
see `org:standards/reasonable-security-perimeter-vs-allowlist-traps`.

Before changing behavior, read:

- [PROJECT.md](./PROJECT.md) for this repository's goal, boundary, public
  surfaces, and delivery proof.
- [.doctrine/project.json](./.doctrine/project.json) for the machine-readable
  project manifest consumed by central audits.

Local validation ladder:

```bash
python3 -m json.tool .doctrine/project.json
git diff --check
```

Workflow changes should also be validated with an Actions workflow linter when
available and by exercising a consumer repository that calls the reusable
workflow.
