# Evidence map: CARS-SF journal paper

Every number in `main.pdf` traces to a file in this repository or to a cited reference. Paths are relative to the repository root.

## Primary sources

| Source | Content |
|---|---|
| `docs/thesis/results.md` | Generated report: main study, ablation, sensitivity, resilience, SliceNet, RL simulation, rounds v1–v4, final evaluation (C1–C11, R1–R3), forecast quality, early 5G study |
| `results/tables/final_summary.csv`, `final_claims.csv`, `final_requirements.csv` | Final predeclared evaluation (seeds 20–24) |
| `docs/thesis/final_evaluation_plan.md` | Predeclared plan, studies, claims, decision rules |
| `docs/VALIDATION_32.md`, `results/tables/v32_*.csv`, `docs/thesis/validation_32_plan.md` | 5G 32-cell validation (seeds 50–54), V1–V5, void runs |
| `docs/EVALUATION_REPORT.md`, `docs/TRACEABILITY.md` | Verdict summary, OVS validation numbers, claim-to-code links |
| `results/slicenet_mininet_metrics.json`, `results/slicenet_transfer.json` | Classifier metrics, confusion matrices, transfer curve |
| `results/rl_training.json` | CEM/PPO and residual RL simulation results |
| `results/tables/resilience_summary.csv` | Outage per fault and healing variant |
| `results/tables/runs.csv` | Per-run values (used for the post-hoc RL replication means) |
| `spec.md`, `ARCHITECTURE.md`, `RL_DESIGN.md`, `docs/RUNTIME_PATH.md` | System description, 5G deployment, control loop, RL design |
| `registries/*.yaml` | Slices, SLAs, floors, CoDel profiles, scenarios, priorities, applications, timelines |
| `RSNSD/dataset/raw/rsnsd_v1.0.manifest.json` | Synthetic dataset rows, class counts, seed, SHA-256, validation score |
| `results/evidence/final_eval_v5/pipeline_manifest.json` | Software versions, code fingerprints |

Paper element names below refer to captions, since numbering changes with layout.

## Section III: design and implementation

| Paper element | Evidence |
|---|---|
| Architecture figure, closed-loop figure, Algorithm 1 (loop, order, 1 s tick, 5-tick replan, 1 Mb/s change threshold, read-back, last-good fallback) | `ARCHITECTURE.md` §1, §4; `core/controller.py` (`CHANGE_THRESHOLD_MBPS = 1.0`); `docs/RUNTIME_PATH.md` |
| Dataset-generation figure, data contract, 4 provenance fields, rejecting validation rules | `features/contract.py` (`SCHEMA_VERSION`, `SOURCES`, `validate`) |
| Schema table (89 columns = 85 shared + 4 RSNSD v1 legacy labels; group counts) | `features/schema_mapper.py` (`SCHEMA_COLUMNS` = 85; legacy columns), `registries/features.yaml` (`schema_column_count: 89`), CSV header of `rsnsd_v1.0.csv` |
| Context-injected radio fields excluded from ML | `features/schema_mapper.py` (`CONTEXT_INJECTED_COLUMNS`, `SHORTCUT_COLUMNS`, `EXCLUDED_FROM_ML`) |
| 108,000 records, 18 scenarios, class counts, seed 42, score 90.77 | `RSNSD/dataset/raw/rsnsd_v1.0.manifest.json` |
| Byte-reproducible generation | `dataset/rsnsd.py` (seed/restore of module RNG) |
| Applications table (16 applications); service-class table (floors, SLAs, CoDel profiles, direction) | `registries/applications.yaml` |
| Measurement definitions (delay, jitter, loss, queueing delay, goodput; 128 B snap) | `ARCHITECTURE.md` §5 |
| Shape-feature table (31 shape features; 5 ms burst gap, 0.5 s idle gap), 3×32 sequence | `features/shape.py` (`SHAPE_FEATURES`, `BURST_GAP_S`, `IDLE_GAP_S`, `SEQ_LEN`, `SEQ_CHANNELS`) |
| Identification figure, RF (200 trees, depth 16, balanced), CNN architecture and training | `classification/slicenet.py`; `classification/online.py` (`EARLY_S`, `MIN_PACKETS`, `MAX_DEFERRALS`, `RECHECK_TICKS`, `RECLASS_CONFIDENCE`, `RECLASS_CONFIRM`) |
| Topology figure and link table (Mininet topology, delays, link settings) | `spec.md` §3; `topology/rural_topology.py` |
| Queue-structure figure (HTB tree, CoDel targets) | `spec.md` §6; `registries/slices.yaml` (`queue`) |
| 5G testbed figure, slice table, testbed properties (5QI 9, cell-site router, 109,042 errors, 44 B offset, 64 sub-flows, 100 Mb/s N3, 10 Mb/s earlier study) | `spec.md` §5–6, §12; `docs/VALIDATION_32.md`; `docs/EVALUATION_REPORT.md` §1 |
| Scenario table (scenarios, demand, priorities, policies, faults), timelines | `registries/scenarios.yaml`, `registries/timelines.yaml` |
| QoS-aware allocator equations (capacity, floor, base, target, guard, regimes, proportional share, protected minimum: floors, base, target, guard, regimes, proportional share, protected minimum) | `slicing/allocators.py` (`QoSAwareAllocator`, constants `BASE_HEADROOM=1.1`, `MAX_HEADROOM=1.6`, `REVERSE_FLOOR=0.5`, `STARVATION_GUARD=0.2`) |
| DCH guarantee equation and water-filling (the earlier heuristic, called "proposed" in the result tables) | `slicing/allocators.py` (`DemandAwareAllocator`), `slicing/allocation_engine.py` |
| Headroom equation and loop (1.15 up, 0.97 down, 3 quiet intervals, 0.25 low fraction) | `core/controller.py` (`_adapt_headroom`) |
| Replanning triggers (2-tick hold, half delay budget) | `core/controller.py` (`_sla_risk`) |
| Self-healing constraints (95 % of backup) | `self_healing/engine.py` (`apply_constraints`, `CORE_HEADROOM`) |
| Safety-gate equation (0.05 Mb/s tolerance, 20 % move limit, at-risk rule) | `slicing/safety.py` |
| Schedulers table (paper names map to result-table names: DCH = proposed, QoS-adaptive = qos_adaptive, etc.) | `registries/schedulers.yaml`; `docs/EVALUATION_REPORT.md` §2 |
| SLA indicator and SLA share equations, mean/worst class SLA | `docs/thesis/final_evaluation_plan.md` (Metrics) |
| 40 ms healthcare tightening, persistent = 3 ticks | `spec.md` §2.1, §8 |
| Self-healing figure (hold-down 5, verify 2/5 ticks, escalate 2 ticks, self-change 1 s, boosts 6 ticks, fail-back 1.5×/0.5 %) | `self_healing/engine.py` |
| Predictive detector (window 6, horizon 5, slope 2 ms) | `self_healing/detector.py` (`PredictiveDetector`) |
| Fault definitions | `registries/scenarios.yaml`; `spec.md` §8.1 |
| No load balancing across paths | `ARCHITECTURE.md` §13 |
| Learning-layer figure, RL state/action (21 and 25 values), CEM 30×16, PPO 200k×3 / 300k×3, γ = 0.9, calibration over 720 ticks | `RL_DESIGN.md`; `scheduler/residual.py`; `results/rl_training.json` |
| Residual equation with protected minimum | `scheduler/residual.py` (`apply_residual`, `RESIDUAL_SCALE = 0.3`) |
| Reward equation | `RL_DESIGN.md` (Reward); `scheduler/reward.py` |
| Semantic state rejected (+0.08 vs 0.25, p = 1.0) | `spec.md` §11 |

## Section IV: results

| Paper element | Value | Evidence |
|---|---|---|
| Software versions | Python 3.12.3, NumPy 2.5.1, pandas 3.0.3, sklearn 1.9.0, torch 2.14.1, SB3 2.9.0 | `pipeline_manifest.json` |
| Mininet 2.3.0, OVS 3.3.9, Docker 29.9.2, Compose 5.6.1, Open5GS 2.7.2, UERANSIM 3.2.6 | | `spec.md` §1, §4.1, §10.1 |
| Campaigns table, run counts | 665 / 540 / 33 / 160 | `experiment_inventory.md`; `docs/EVALUATION_REPORT.md` §0 |
| Run durations (40 s default, 45 s resilience, 60 s online RL) | | `configs/experiments/thesis.yaml` |
| Development-rounds table (v1–v4) | | `docs/EVALUATION_REPORT.md` §6 |
| Identification table, confusion figure (RF 0.947/0.940, CNN 0.858, confusion counts, 3,490/1,207, CNN 62 epochs, best 52) | | `results/slicenet_mininet_metrics.json` |
| Transfer figure (0.104, 0.614, 0.860, 0.898; measured-only 0.934) | | `results/slicenet_transfer.json` → `paper/data/transfer.csv` |
| C10 −0.004 [−0.014, 0.006] | | `final_claims.csv` |
| First-decision 1.5 s, 89 %/92 % | earlier exploratory run | `docs/EVALUATION_REPORT.md` §5 |
| 5G SliceNet 0.902/1,860; general 0.681; education 0.844; offline 0.933 | | `docs/VALIDATION_32.md`; `spec.md` §11 |
| Main study: healthcare 0.890 vs 0.773 (p = 0.001); CEM utility +0.007 (p = 0.018) | | `docs/thesis/results.md` (RQ1/RQ3) |
| Ablation values | | `docs/thesis/results.md` (RQ2) |
| Contended-conditions table, class-SLA figure (per-scheduler and per-condition means, CIs) | | `final_summary.csv` → `paper/data/final_contended_means.csv`, `final_class_sla.csv` |
| C1 +0.043 [−0.006, 0.093], r 0.374, Holm p 0.58; C2 −0.000 [−0.023, 0.022] | | `final_claims.csv` |
| Harvest@50 0.94 in v4 | | `docs/TRACEABILITY.md` (C1 row) |
| R1 5/5 (school mislabelled), R2 0/540, R3 0/240 | | `final_requirements.csv`; `docs/EVALUATION_REPORT.md` §0 |
| OVS: 0.50→0.74→0.86; 0.65→0.93→0.98; fiber cut 0.15 s; 0 false failovers | | `docs/EVALUATION_REPORT.md` §0; `docs/TRACEABILITY.md` |
| C3a, C3b, C4, C5, C6a/b values | | `final_claims.csv` |
| Forecast MAE 6.8 / 7.5 / 8.1 Mb/s over 1,920 decisions | | `docs/thesis/results.md` (forecast quality) |
| Simulation table (CEM +3.7 %, PPO +3.0 %, residual +3.2/3.3/3.6 %, held-out −2.2/−0.4/−0.1 %, 1.3× +0.7 to +2.1 %) | | `results/rl_training.json` |
| C7, C8, C9 values | | `final_claims.csv` |
| Post-hoc fresh replication means (0.969 vs 0.920; 0.878 vs 0.874) | descriptive, computed for the paper | `results/tables/runs.csv` rows `posthoc_rl_online_fresh__*`, `final_rl_online_nolearn__*` |
| 24–30 transitions per run (v4) | | `docs/thesis/results.md` (online residual table) |
| Outage figure (outage per fault/variant) | | `resilience_summary.csv` → `paper/data/resilience_outage.csv` |
| C11 −9.96 s [−13.99, −5.92], r −0.974, Holm p 0.010 | | `final_claims.csv` |
| 25 verified, 0 unverified, 3 escalations, median 1.965 s; predictive 0.019 vs 0.184 s; full vs reactive-only paired values | | `docs/thesis/results.md` (RQ4) |
| 5G healing: 15/15 verified, 0.034 s, 5 s early switch | | `docs/VALIDATION_32.md` |
| 5G cell table, arm pass counts, nine failing cells and causes | | `docs/VALIDATION_32.md`; `v32_cells.csv` → `paper/data/v32_pass_counts.csv` |
| V1–V5 values | | `results/tables/v32_claims.csv` |
| 173/81/92 proposals, 633 read-backs, 17 triggered runs, void runs | | `docs/VALIDATION_32.md` |
| Early 5G study: 349 vs 798 ms | 3 seeds, 10 Mb/s | `docs/thesis/results.md` (RQ8) |
| Forest figure | | `final_claims.csv`, `v32_claims.csv` → `paper/data/forest.csv` |
| Statistics: Wilcoxon, t-interval, rank-biserial, Holm, CI-decided margins | | `docs/thesis/final_evaluation_plan.md` |
| Consolidated-measurements table and problem-assessment table | compiled from rows above | |
| Research-gap table, problem-to-design figure | synthesis of Sections II–IV; citations as listed in the paper | |

## Figures: sources and data

All diagrams are TikZ in `paper/figures/*.tex`; all plots are PGFPlots reading `paper/data/*.csv`, which `paper/scripts/extract_data.py` writes from `results/`. Rerun with `.venv/bin/python paper/scripts/extract_data.py`. The confusion matrix (Fig. 9) hard-codes the counts from `results/slicenet_mininet_metrics.json`.

## References

Each reference was checked against a publisher, standards-body, repository or project page during writing. The SliceNet paper [Badawadagi and Manoj Kumar] was verified from the PDF in `Literature/`, as was Limani et al. (NFV-SDN 2024).
