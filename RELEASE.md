# Release 1.0.10 candidate

This is a local release candidate based on merged source correction PR3. Preparing this document, distributions and workflow does not publish a package or establish that PyPI is configured to accept this workflow.

## Changes carried by this release

Version 1.0.10 makes remote metering explicit opt-in, keeps the local calculation limits, corrects tool descriptions and removes unsupported compliance/plan claims. The dependency stays on the implemented MCP SDK v1 API. Operators who intentionally need the metadata-only metering request must set MEOK_ENABLE_REMOTE_METERING=1. The unused MAC helper now requires an explicit key.

The five calculations, their helpers and music tables have been compared with the published 1.0.9 source. The 1.0.9 wheel and source archive contain identical server/auth files. The new release check retains a pinned AST baseline for ten functions and thirteen assignments; intentional removal of the unused duplicate meter and the historical pricing-URL change are documented.

## Proposed publisher binding — not verified

| Field | Proposed value |
| --- | --- |
| PyPI project | music-production-ai-mcp |
| GitHub owner | CSOAI-ORG |
| GitHub repository | music-production-ai-mcp |
| Workflow filename | pypi-publish.yml |
| Workflow location | .github/workflows/pypi-publish.yml |
| GitHub environment | pypi |

This binding is proposed and has not been verified by this release candidate. Its presence in a source file does not establish that a publisher or protected environment exists. No publisher, API token, environment protection or credential is created by preparing these files.

Before enabling or dispatching the workflow, a maintainer must read the existing project's trusted-publisher configuration and GitHub environment state through the normal account UI. The repository, workflow filename and environment must match the verified binding. Record any required change explicitly; do not present the proposed values as existing access.

## Workflow behavior

The correctly located workflow uses manual dispatch, requires main plus an exact source commit and version, and checks that the requested version is not already published. It runs the scoped source tests, checks the published-calculation baseline, builds both distributions, verifies their source and metadata, and exercises the installed wheel through real stdio in a separate environment.

Only the verification job's package artifact is passed to the publication job. Downloaded artifact digest mismatches fail. OIDC permission is confined to the publication job, which references the proposed pypi environment. The action references are pinned to inspected official release commits.

This workflow does not run on a GitHub release event. That prevents a PyPI dispatch from also triggering this repository's existing Smithery release hook. No GitHub release or Smithery publication is part of this candidate.

## Reproduce locally before publication

Use Python 3.11 for the release tooling and a dedicated environment:

~~~sh
python -m pip install . pytest build twine
python -m pytest tests -k "not health" -q
python scripts/verify_release.py --version 1.0.10 --check-unpublished
python -m build --outdir dist
python -m twine check --strict dist/*
python scripts/verify_release.py --version 1.0.10 --dist-dir dist \
  --output release-checks/distributions.json
~~~

Install the built wheel into a separate virtual environment and run scripts/smoke_installed.py with that environment's Python and --version 1.0.10. The script starts the installed console executable from a temporary directory, initializes MCP, checks the exact five-tool inventory and calls every tool with synthetic inputs. It does not contact the live metering endpoint.

The release gate additionally requires --source-sha with the full reviewed commit and --require-clean. Those checks intentionally refuse an uncommitted candidate. The HTTP wrapper remains outside this release's stdio checks; the broader legacy lint baseline is not claimed to be clean.

## Dispatch and readback

After the candidate is reviewed, committed, pushed and merged, re-run the gate at the final main commit. Confirm the exact trusted-publisher/environment binding before using manual dispatch with release_version=1.0.10 and source_sha set to that reviewed commit.

A successful source test or workflow preparation is not a completed upload. After a real publication, independently read back PyPI's version metadata and both archive digests; download the released wheel and source archive, compare their contents with the workflow artefacts, and run the installed-wheel stdio check again. Confirm that the rendered README, dependency constraint and version metadata reflect the corrected package before describing PyPI as fixed.

Earlier 1.0.9 files are historical artefacts and are not overwritten by 1.0.10. No other catalogue package or external directory verdict is changed by this release.
