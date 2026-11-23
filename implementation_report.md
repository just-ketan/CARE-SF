# CARS-SF implementation and evidence report

## Scope and canonical path

Repository audit basis: `README.md`, `ARCHITECTURE.md`, `docs/RUNTIME_PATH.md`, `docs/AUDIT.md`, `docs/EVALUATION_REPORT.md`, `docs/TRACEABILITY.md`, `docs/thesis/results.md`, `docs/VALIDATION_32.md`, registries, execution modules, final evaluation tables, and pipeline manifests. The active canonical implementation is the repository-root `core/`, `topology/`, `traffic/`, `telemetry/`, `context/`, `slicing/`, `monitoring/`, `classification/`, `scheduler/`, and `self_healing/` pipeline. `RSNSDv2/` and `MininetSims/` are deprecated predecessors. Root `RSNSD/` is the frozen synthetic v1 dataset package; `dataset/rsnsd.py` is the current reproducible generator/contract path.

The top-level path is: seeded context/scenario and traffic → Mininet rural topology or 5G deployment → telemetry/endpoint capture → feature windows and contract validation → optional SliceNet flow mapping → demand/context scheduler → safety validator and HTB enforcement → SLA monitoring and self-healing → per-run summaries, transitions, and aggregate evaluation. Components are connected where the runtime path shows an interface; the synthetic dataset generator does not itself instantiate Mininet traffic, and the RL policy does not directly write arbitrary bandwidth rates.

## Component status

| Component | Status | Evidence and boundary |
|---|---|---|
| Project orchestration and interfaces | Implemented and tested | `core/orchestrator.py`, `core/controller.py`, `core/interfaces.py`, pipeline manifest and live integration tests |
| Context/scenario generation | Implemented and tested | `context/engine.py`, YAML registries; scenario/timeline event drives traffic demand and policy priorities |
| Synthetic RSNSD generation | Implemented and tested | `dataset/rsnsd.py`, `features/contract.py`; deterministic seed, provenance manifest and validation. RSNSD v1 remains synthetic bootstrap data |
| Dataset schema/storage | Implemented and tested | 89-column shared CSV/sequence contract; source/seed/config provenance, label-vs-feature split, rejecting validation. No relational database schema is part of canonical storage |
| Traffic generation | Implemented and tested | Seeded VBR video, VoIP, IoT, on/off, web/TCP, bulk and DASH-like models in `traffic/`; parametric, not trace-driven |
| Mininet topology | Implemented and tested | `topology/rural_topology.py`; two UEs/class, edge/core, 100-Mb/s rural bottleneck, 20-ms fiber, 50-Mb/s backup. Namespace Linux bridge integration is repeatable |
| Open vSwitch | Implemented and experimentally validated | OVSBridge/QoS backend; a smaller dedicated run set verifies per-direction shaping and kernel read-back. Most repeatable no-sudo runs use Linux bridges |
| Open5GS/UERANSIM | Implemented and experimentally validated as a testbed | 5GC and GTP-U path; per-service S-NSSAI/DNN/UE, HTB enforcement at UPF transport. UERANSIM radio is simulated; no RAN scheduling |
| Telemetry / feature extraction | Implemented and tested | PCAP matching, one-way delay/loss, five-second windows, counters, queue stats, probes and health checks; telemetry fallback is explicit and tagged |
| SliceNet classifier | Implemented and experimentally validated | RF and 1D-CNN, measured group holdouts, confidence abstention, optional in-loop per-flow HTB rules; offline and in-loop results differ and are reported separately |
| Service-aware allocation | Implemented and experimentally validated in defined conditions | Proposed and QoS-aware allocators, demand estimation, floors, degradation ordering, borrowing and safety validation; gains are contextual and may trade off noncritical classes |
| QoS enforcement and SLA monitoring | Implemented and experimentally validated | HTB/fq_codel per direction, monitored latency/loss/satisfaction, rate read-back; failed application keeps last good rates |
| RL policies | Implemented; simulation-tested; live benefit unsupported | CEM/PPO and bounded residual policies; shared reward and live transition logging. Simulator uplift is not reproduced as statistically meaningful network QoS gain |
| Self-healing | Implemented and experimentally validated in emulation/testbed | Fiber/backhaul failover, repeated-cut handling, OAM-style check, two-tick restore verification and escalation; core-switch outage is not recoverable without alternate route |
| Eight scenario matrix | Implemented and tested | normal, school, harvest, disaster, medical emergency, fiber cut, backhaul degradation, core-switch failure; additional repeated-cut/timeline cases exist |
| Research limitations | Confirmed | Rural propagation and load are modeled, not field-measured; no live radio, no demonstrated standards compliance, and no claim that all SLAs pass in overload |

## Data and network detail

The feature contract records measurements/derivations separately from labels, context and provenance. Inputs include packet size/timing/direction/counts, flow duration, delivered throughput/goodput, matched latency and jitter/loss, queue drops, OVS counters and host load where available. `service_class`, application labels, priority, DSCP, ports, timestamp, and scenario-injected radio features are excluded from ML feature inputs to prevent shortcuts/leakage. The classifier maps flows into healthcare, education, agriculture, or general classes. Applications include video, voice, periodic sensors, web/TCP and chunked TCP; each has registry-level SLA thresholds.

The Mininet path shapes a shared rural uplink rather than modeling radio resource blocks. Edge-hosted agriculture and some healthcare endpoints coexist with core-bound education/general traffic. The primary backhaul and standby link have configured delay/capacity. The Open5GS/UERANSIM deployment maps each service to an S-NSSAI and DNN, with UPF-side transport queues. This establishes a user-plane integration experiment, not 5G RAN slice scheduling.

## Evidence summary

The final predeclared Mininet study supports a context-sensitive healthcare SLA effect when context is informative (+0.032, 95% CI [0.013, 0.050], Holm p=0.023), and full healing reduces core-bound outage versus no healing by approximately 9.96 s (95% CI magnitude [5.92, 13.99], Holm p=0.010). Measured-flow Random Forest macro F1 is 0.9471 on held-out run×UE groups. QoS-targeted allocation improves some emergency healthcare outcomes but pooled critical-class gain is nonsignificant and agriculture can regress. Live residual RL does not significantly outperform its QoS heuristic; online-learning evidence has a prior-checkpoint confound. In separate 5G-core runs, rules improve healthcare SLA over no slicing, but the full system passes 23 of 32 class-scenario cells and RL adds no measurable advantage.

Detailed experiment identities and artifacts are in [experiment_inventory.md](experiment_inventory.md). Claim-by-claim implementation, metric, result, and limitation traceability is in [claim_evidence_matrix.md](claim_evidence_matrix.md). Existing reports remain the authoritative source for full experimental methods and results.

## Author metadata

The repository and supplied brief did not identify publication authors, affiliations, or corresponding-author details. `main.tex` uses a project-author placeholder that must be replaced before submission; the paper content and evidence do not depend on that metadata.
