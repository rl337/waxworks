# Separate renderer selection, execution and numerical verification

## Context

Inspection, motion queries and Riverbed optical tracing have different inputs
and accuracy limits. GPU availability varies by process. Production sources,
checkpoints and outputs must stay under local ownership.

## Decision

Use constructor-injected RenderActions through WaxworksConfig. Separate
runtime discovery from backend eligibility. Preserve explicit choices and
allow reported software fallback only for automatic inspection selection.
Keep local execution as the default. A named SSH target opts into one bounded
worker with verified inputs, verified output and temporary device resources.
Share uploaded geometry within an optical batch. Use local FrameActions
receipts to decide which frames need resubmission.

Keep the CPU rational replay and GPU double-precision replay distinct.
Both start with packed geometry. A warning triggers extra work before shading.
A missed candidate may require an independent audit.

## Alternatives and consequences

A persistent server could amortise compilation across requests but would
leave state on a shared workstation. Per-frame compilation would discard
reuse within a batch. The selected approach pays startup per batch and
retries a failed transfer from the most recent verified local receipts.
The idle check cannot reserve the GPU. A lost connection can prevent the
client from confirming cleanup.

## Validation

PERF-12 through PERF-16 cover the offline checks and separate hardware
studies. See the native rendering guide for measured GB10 results. Native
Metal parity and full film acceptance remain separate decisions.
