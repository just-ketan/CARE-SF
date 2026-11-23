# CARS-SF: A Complete Project and Design Guide

> **Purpose.** This is the long-form orientation document for a person or language model that has not seen this repository. It explains what the system is, why its major pieces are designed as they are, which files are authoritative, how data and control move through the implementation, what each configuration means, how the experiments are organized, and where implementation ends and future work begins.
>
> **Evidence rule.** The root implementation and active registries define runtime behavior. Architecture prose explains intent and rationale, but if prose disagrees with code/configuration, follow the code and configuration. A component is not considered operational just because a class or old document mentions it.

## 1. What this project is

CARS-SF means **Context-Aware Rural Service Slicing Framework**. It is a research system for sharing constrained rural-network transport capacity among four service groups:

1. healthcare,
2. education,
3. agriculture,
4. general Internet.

Its main idea is to allocate transport bandwidth according to service needs, measured or estimated demand, operating context, and QoS outcomes. It classifies flows when a device carries more than one service, installs queue rules, checks whether those rules actually took effect, monitors class-level SLAs, and responds to supported backhaul failures. Optional CEM/PPO learning policies can influence the allocator, but do not replace the allocation safety rules.

The implementation has two network backends:

- **Mininet emulation:** Linux namespaces, virtual Ethernet links, Linux bridges for unprivileged integration runs or Open vSwitch for privileged runs. This is the main environment for detailed network experiments.
- **Open5GS + UERANSIM:** a real 5G core control plane and GTP-U user plane in Docker with a simulated radio. CARS-SF applies queues on the transport path/UPF side. This is not an over-the-air experiment and has no RAN resource scheduler.

The framework is therefore best described as an **integrated, experimentally instrumented service-aware transport slicing and recovery system**. Do not call it a complete 5G RAN slicing implementation, a standards-compliant network-slice orchestrator, or a field-tested rural network unless those limits change and new evidence supports those statements.

## 2. Fast mental model

```text
Scenario / clock / alert ─┐
Application traffic ──────┼─> Network (Mininet or 5G user plane)
                          │             │
                          │             ├─> counters, probes, packet captures
                          │             │              │
                          │             │              ├─> QoS monitor + failure detector
                          │             │              └─> flow features -> SliceNet
                          │             │                             │
                          └─────────────┴─> demand/context -> allocator <- optional RL
                                                               │
                                                        safety validator
                                                               │
                                               HTB/fq_codel actuation + read-back
                                                               │
                                            recovery, new telemetry, next interval
```

Three important distinctions:

- **A flow class is not a bandwidth allocation.** SliceNet maps a flow to healthcare, education, agriculture, or general; the allocator then combines class demand and policy to determine rates.
- **A proposed action is not a verified action.** The enforcement layer checks command outcomes and reads rates back from the kernel. Failed updates retain the last known good plan.
- **An implemented mechanism is not necessarily an experimentally successful hypothesis.** Context changes allocations, but broad context-aware gains are weak; RL executes, but live RL improvement has not been established; self-healing has measured support in the tested failure cases.

## 3. How to navigate this repository

### 3.1 Authority and document precedence

Use this precedence when sources differ:

1. **Current executable code and active YAML registries** for what runs.
2. **`ARCHITECTURE.md`, `docs/RUNTIME_PATH.md`, `spec.md`** for the current architecture, interfaces, and 5G path (verify any dated detail against code).
3. **`docs/TRACEABILITY.md`, `docs/VALIDATION_32.md`, `docs/thesis/results.md`** for evaluated behavior and claim verdicts. Check fingerprints and dates before reusing historical findings.
4. **`README.md`, `docs/EXECUTION_GUIDE.md`** for onboarding and commands.
5. **`architecture.md`, `RSNSD/README.md`, old proposal PDFs and old experiment artifacts** for original motivation or historical context only.

Some reports are intentionally preserved even when old. For example, `docs/AUDIT.md` has an October audit and later November addenda; `docs/VALIDATION_32.md` is a separate later 5G study; old baseline and QoS evaluation rounds are development history, not substitutes for the predeclared final evaluation. `deployment/edge_config.yaml` is an old deployment sketch and explicitly contains stale interface/model names and disables Open5GS; do not treat it as the active deployment definition.

### 3.2 Active code map

| Area | Main files | Responsibility |
|---|---|---|
| Registries | `registries/*.yaml` | Applications, scenarios, slices, timelines, schedulers, features, QoS thresholds |
| Runtime composition | `core/orchestrator.py`, `core/controller.py`, `core/interfaces.py`, `core/config.py` | Compose one run, execute control loop, define replaceable stage contracts |
| Network | `topology/rural_topology.py`, `deployment/5g/stack5g.py` | Mininet and 5G network adapters |
| Traffic | `traffic/models.py`, `traffic/generator.py`, `traffic/sink.py`, `traffic/orchestrator.py`, `traffic_models/` | Seeded workload creation and endpoints |
| Context | `context/engine.py`, `scenario/engine.py` | Clock/calendar/alerts/admin override and context transitions |
| Monitoring | `telemetry/collector.py`, `monitoring/monitor.py`, `monitoring/qos_monitor.py` | Network measurement, health and SLA state |
| Flow features | `features/packet_capture.py`, `features/extractor.py`, `features/shape.py`, `features/contract.py`, `features/schema_mapper.py` | Packet matching, flow windows, schema, provenance and validation |
| Classification | `classification/slicenet.py`, `pipeline.py`, `online.py`, `train.py` | Offline models, evaluation and optional online flow assignment |
| Slicing | `slicing/demand_estimator.py`, `priority_engine.py`, `allocators.py`, `directions.py`, `safety.py`, `qos_enforcer.py` | Demand, priorities, allocation, validation and actuation |
| Learning | `scheduler/env.py`, `env_seq.py`, `env_dir.py`, `agent.py`, `train.py`, `residual.py`, `transitions.py`, `reward.py` | CEM/PPO environments, policies, shared reward and live transition log |
| Recovery | `self_healing/detector.py`, `engine.py`, `injector.py`, `recovery.py` | Failure injection/detection, failover, fail-back and verification |
| Analysis | `analysis/metrics.py`, `experiments/aggregate.py`, `report.py`, `plots/` | KPIs, paired comparison, CIs and figures |
| Reproducibility | `run_pipeline.py`, `experiments/run_matrix.py`, `core/provenance.py` | Fail-fast pipeline, run fingerprints, resumable matrices and manifests |
| 5G deployment | `deployment/5g/docker-compose.yml`, `run_5g.py`, `open5gs/`, `ueransim/` | Docker 5GC/RAN simulation and 5G test driver |
| Tests | `tests/`, `tests/integration/` | Unit/contract and end-to-end emulated checks; tests are not performance results |

`MininetSims/` and `RSNSDv2/` are deprecated predecessors. The root packages above are canonical. `RSNSD/` contains the frozen v1 dataset package and references; current reproducible data generation is `dataset/rsnsd.py` with the shared contract in `features/contract.py`.

## 4. Architecture and planes

### 4.1 Logical planes

| Plane | Implemented responsibilities | Key boundaries |
|---|---|---|
| Data plane | UE/service traffic, shared uplink, edge/core/backhaul, UPF N3/N6 paths | Mininet shapes transport; 5G shapes transport queues at two N3/UPF points, not radio resource blocks |
| Monitoring plane | HTB and fq_codel counters, interface deltas, probes, link watcher, endpoint PCAP matching, telemetry-health metadata | Missing/stale measurements are unhealthy, not silently interpreted as zero load |
| Control plane | Context and demand, priorities, allocation, safety validation, HTB update/read-back | Default policy is rules-based; a learned policy influences a bounded input/action |
| Intelligence | SliceNet flow classification; CEM/PPO and residual policies; optional prediction | These components are optional compositions and only evaluated in some experiments |
| Recovery | Failure detection, primary quarantine, backup activation, route/link health, verified fail-back/escalation | The recovery state machine is separate from RL; a core-switch outage with no alternate route can only be diagnosed/escalated |

### 4.2 Runtime execution, one run

`run_experiment.py` or the namespace integration harness builds a run configuration; `core/orchestrator.py` owns the lifecycle. The typical Mininet tick follows this order:

1. Advance `ContextInferenceEngine` from scenario, clock, timeline events, and overrides. On context changes, traffic can be re-spawned with new demand.
2. Apply scenario fault injection if configured.
3. Poll interfaces, HTB/fq_codel counters, probes and link state; collect OVS counters only on the OVS backend.
4. Update per-class/per-flow QoS monitoring and telemetry-health status.
5. Run reactive and predictive failure detection; execute and verify healing actions if appropriate.
6. Score the interval that has just ended. Reward is attributed to the allocation/action/context that governed that interval, preventing next-action credit leakage.
7. Update demand estimates each tick. Recompute rates after a context/healing event or at the 5-tick control interval (some QoS schedulers can react on the next tick to an SLA risk).
8. Pass the plan through safety checks; if rates change by at least 1 Mb/s, apply HTB/queue settings and read back the kernel state. Preserve the prior good allocation on failure.
9. Optionally classify unassigned/mixed-UE flows and install per-flow rules.
10. Write run summary, data contract result, feedback, slice monitor records and (where applicable) RL transition records. Teardown is in a `finally` path; SIGTERM is routed through cleanup.

5G uses `deployment/5g/run_5g.py::run_loop` and the same policy/controller concepts through `stack5g.py`, with additional 5G monitoring and persistent-violation triggering. Its documented order is context → faults → telemetry → healing → reward → classification → QoS state → controller decision → safety gate → HTB enforcement.

## 5. Network topology and placement

### 5.1 Mininet topology

The primary Mininet topology in `topology/rural_topology.py` is a three-tier model:

```text
UEs (four service groups) -- s_rural == 100 Mb/s rural link == s_edge -- 20 ms fiber -- s_core
                                    (one shared bottleneck)       |                      |
                                                              edge services          core service
                                                                  `-- standby 50 Mb/s / 40 ms --'
```

- Switches: `s_rural` DPID 1, `s_edge` DPID 2, `s_core` DPID 3.
- Switch class: normally `OVSBridge` in privileged OVS experiments; standalone learning switch, no external OpenFlow controller. The reference controller binary is not assumed to exist.
- Unprivileged integration runs use Linux bridges inside user/network namespaces. They keep virtual links, shaping, traffic, capture and faults but are not OVS measurements.
- Two UEs per service by default; the constructor allows 1–9. Optional mixed UE `h_mixed` is `10.0.1.60` for classification experiments.
- Address bases: healthcare `10.0.1.10+`, education `.20+`, agriculture `.30+`, general `.40+`. Edge subnet `10.0.2.0/24`; core subnet `10.0.3.0/24`.
- Servers: `srv_edge` 10.0.2.10, `mec_hlt` .20, `mec_ctv` .30, `srv_core` 10.0.3.10.
- Access links are deliberately left unshaped so the common rural link, not incidental UE link rates, is the congestion point.
- Rural uplink capacity defaults to 100 Mb/s full-duplex. The backup defaults to 50 Mb/s and 40 ms; primary fiber propagation is 20 ms.
- Delay placement is deliberate: access 2 ms + rural link 5 ms + server link 1 ms = 8 ms UE-to-edge; core paths add 20 ms = 28 ms; backup core path adds 40 ms = 48 ms. Propagation delay is placed at destination-facing switch egress ports because QoS enforcement owns the bottleneck qdiscs and sender capture sees packets after its egress qdisc.
- The standby link starts administratively down. Healing only changes `s_edge`-side link ports and quarantines primary before enabling backup, preventing an L2 loop without relying on STP.
- Interface names include switch names and stay within Linux's 15-character limit because LinuxBridge requires this convention.
- Flat L2 subnets are given explicit on-link routes across hosts/servers; this is a controlled emulation convenience, not a production routing design.

### 5.2 5G Docker topology and placement

`deployment/5g/docker-compose.yml` creates a Dockerized core and test network. Open5GS is 2.7.2; UERANSIM is 3.2.6; MongoDB stores subscribers. One gNB and one UE per service have separate PDU configuration. Main networks are:

| Segment | Example subnet / function |
|---|---|
| `ran` | 10.79.0.0/24; UEs ↔ simulated gNB |
| `cell` | 10.78.0.0/24; gNB ↔ cell-site router |
| `core` | 10.80.0.0/24; N2/N3 and 100-Mb/s modeled rural transport segment |
| `n6` | 10.81.0.0/24; UPF data network / edge services |
| `fiber` | 10.83.0.0/24; primary backhaul, 20 ms |
| `backup` | 10.84.0.0/24; standby backhaul, 40 ms, 50 Mb/s |

The `cell_site` container is a router in front of N3, chosen so shaping does not throttle the gNB's own GTP UDP sender. `upf_tap` shares the core namespace and shapes downlink at `ogstun`. `dn` and `dn_core` represent edge and core traffic destinations. Traffic sidecars share each UE's namespace. The live controller is placed at edge/MEC next to UPF: it sees decapsulated user traffic, can reach both transport enforcement points, and remains available if the fiber to the remote core goes down. It is not a Near-RT RIC; UERANSIM has no E2 radio-control interface.

The service profiles use separate S-NSSAI / DNN / address pools:

| Service | S-NSSAI | DNN | UE pool |
|---|---|---|---|
| Healthcare | SST 2 / SD 000001 | `health` | 10.60.0.0/24 |
| Education | SST 1 / SD 000002 | `edu` | 10.61.0.0/24 |
| Agriculture | SST 3 / SD 000003 | `agri` | 10.62.0.0/24 |
| General | SST 1 / SD 000004 | `internet` | 10.63.0.0/24 |

Provisioning is static. Runtime allocation changes do not update PCF, SMF or core policy, and all UEs use 5QI 9 in the validation. These details limit what the 5G-core experiment demonstrates.

## 6. Service model, QoS, and workload configuration

### 6.1 Four service queues

The service-centric queue mapping is in `registries/slices.yaml`.

| Class | HTB ID / priority | Minimum rate | SLA: delay / jitter / loss | Minimum satisfaction | SLA queue profile (target / interval) |
|---|---|---:|---|---:|---|
| Healthcare | `1:10` / 1 | 5 Mb/s | 50 ms / 10 ms / 1% | 0.95 | 12 / 120 ms |
| Education | `1:20` / 2 | 2 Mb/s | 150 ms / 30 ms / 2% | 0.80 | 25 / 250 ms |
| Agriculture | `1:30` / 3 | 1 Mb/s | 250 ms / 50 ms / 2% | 0.80 | 25 / 250 ms |
| General | `1:40` / 4 | 1 Mb/s | 500 ms / 200 ms / 5% | 0.50 | 5 / 100 ms (default best-effort profile) |

The minimum rates are protected floors when feasible; they do not create capacity under overload. CoDel target logic is tied to remaining SLA queue-delay budget after propagation: about 30% of budget, capped at 25 ms; interval is ten times target. Healthcare's 50-ms SLA minus 8-ms edge propagation yields about 12 ms. Education/agriculture hit the cap. General traffic intentionally keeps a short best-effort queue. fq_codel defaults are used by non-SLA queue profiles.

The comparison baseline maps technology categories into three fixed classes, not the four service classes: URLLC `1:10` / 20% capacity, eMBB `1:20` / 70%, mMTC `1:30` / 10%. This is the `tgpp` baseline mapping; it is not a claim that the implementation reproduces all 3GPP slicing standards.

`registries/qos_thresholds.yaml` may only **tighten** class thresholds for a scenario. For disaster and medical emergency healthcare, the latency target tightens from 50 to 40 ms. Validation rejects relaxations so a hard scenario cannot be made to pass by weakening its target.

### 6.2 Application catalogue

`registries/applications.yaml` is the single source of truth for spawnable applications, their traffic models, direction, server, protocol, DSCP marker, nominal bitrate and per-application SLA. DSCP exists as a traffic mark/configuration field; it is excluded from ML features and service classification. The app catalogue includes:

| Class | Applications (model; nominal rate) | Direction and role |
|---|---|---|
| Healthcare | Telemedicine (`vbr_video`, 4 Mb/s); ECG (`iot_periodic`, 0.08); emergency voice (`voip`, 0.03); ambulance telemetry (`onoff`, 1.5) | UE→edge, mainly UDP; urgent and low-delay mixture |
| Education | Live classroom (`vbr_video`, 20); digital library (`bulk_tcp`, 40); online exam (`web_tcp`, 3); LMS (`web_tcp`, 8) | Predominantly core→UE; mix of real-time video and elastic downloads/web |
| Agriculture | Soil sensors (`iot_periodic`, 0.0008); weather station (`iot_periodic`, 0.0008); crop drone (`vbr_video`, 8); irrigation (`onoff`, 0.2) | UE→edge; low-rate telemetry plus burst/video demand |
| General | Web browsing (`web_tcp`, 4); DASH/video (`chunked_tcp`, 15); social media (`web_tcp`, 3); mobile banking (`web_tcp`, 0.5) | Predominantly core→UE, elastic TCP/best effort |

Traffic parameters (video frame rate/GOP, IoT period/packet size/jitter, voice on/off/pps, TCP rate, response size, request bytes, chunk interval) are stored next to each app. Scenario demand scales the catalogue rather than changing its service semantics. Each app is run as two independent streams (second port +1000); two independent streams create more realistic aggregate burst variation than one stream at twice the nominal rate.

### 6.3 Scenario profiles

`registries/scenarios.yaml` defines the canonical eight evaluated contexts. Values below are configured demand priors in Mb/s, not always measured traffic or a guarantee of delivered rate. Context weights are the baseline priority matrix; the degradation field defines how overload is rationed by the QoS-aware allocator.

| Scenario | H / E / A / G demand | H / E / A / G context weight | Overload policy / fault |
|---|---|---|---|
| Normal | 20 / 20 / 20 / 20 | 5 / 4 / 3 / 1 | proportional |
| School | 5 / 80 / 10 / 50 | 5 / 5 / 2 / 1 | proportional |
| Harvest | 5 / 20 / 80 / 50 | 5 / 3 / 5 / 1 | proportional |
| Disaster | 90 / 5 / 5 / 20 | 10 / 1 / 1 / 1 | healthcare-first priority degradation |
| Medical emergency | 95 / 5 / 5 / 10 | 15 / 1 / 1 / 1 | healthcare-first priority degradation |
| Fiber cut | 40 / 15 / 15 / 30 | 10 / 2 / 2 / 1 | priority; cut at 1/3, repair at 2/3 |
| Backhaul degradation | 40 / 15 / 15 / 30 | 10 / 2 / 2 / 1 | priority; impairment from 20%, cut at 70%, delay/loss steps |
| Core-switch failure | 40 / 15 / 25 / 30 | 10 / 2 / 3 / 1 | priority; core switch down at 1/3, repair at 2/3 |

Durations are configured per scenario, usually 60 ticks, 45 for fiber/core fault cases and 30 for medical emergency. `network_load_pct` is context metadata; it must not be confused with actual measured link utilization. Priority rationing protects configured important classes but can reduce agriculture/general SLA in emergencies. Proportional rationing reduces shortfalls evenly and can create its own trade-offs, including the observed harvest-at-50-Mb/s healthcare regression in the final policy.

### 6.4 Timelines

`registries/timelines.yaml` maps simulated clock/calendar state to scenarios:

- Calendar: harvest months 3, 4, 10, 11; school days Monday–Friday (0–4), 08:00–15:00; harvest hours 06:00–18:00.
- `rural_day`: harvest weekday beginning 07:00; each run tick advances 10 simulated minutes; flood alert around tick 12 and clears at tick 24.
- `school_week`: weekday school morning outside harvest, no injected alert.
- `medical_night`: 22:00 start, 5 minutes/tick; medical alert at tick 6, clears at 30.
- `admin_override`: pins disaster at tick 3, clears override at 20.
- `load_ramp`, `load_surge`, `emergency_ramp`: controlled changes to offered-load scale. Ordinary controllers do not get advance knowledge; `qos_oracle` is an explicit upper-bound comparison.

## 7. Data model and measurement design

### 7.1 There is no canonical relational database

The project stores experiment data as CSV/NPZ/JSON/JSONL and manifests. It does **not** define a relational database with tables, foreign keys or an ERD in the active pipeline. Avoid inventing database tables. Flow IDs and provenance keys connect records across files; these are not SQL relations.

### 7.2 RSNSD and the common contract

- `RSNSD v1` is a synthetic bootstrap dataset based on rural service/application profiles. It helps develop and initially compare classifiers; it is not captured rural traffic.
- Current generated dataset path: `python -m dataset.rsnsd --seed N` (or pipeline dataset stage). With standard settings it produces 108,000 rows across 18 synthetic scenario profiles. The generator is seeded, uses stable identifiers/port derivation, and emits a manifest with hash/config/class counts/validation.
- `features/contract.py` defines `rsnsd-contract-2.0`, shared by `synthetic_rsnsd`, `mininet_measured`, and `5g_core_measured`. Records are stamped with source, schema version, seed and config ID.
- Validation rejects missing columns, invalid taxonomy, nonnumeric fields, impossible negatives/ranges, loss outside 0–100, goodput greater than throughput, inconsistent packet counts, wrong source/schema and related physical inconsistencies. It rejects instead of silently coercing questionable data.
- Provenance categories distinguish measured, derived, configured, synthetic, label, identifier and source/provenance fields.
- For dataset training/evaluation, hold out whole RSNSD scenarios or measured run×UE groups; random row splits leak related temporal windows. CNN validation groups are separated from training groups.

### 7.3 Schema field groups

The canonical base schema has 89 columns. Five telemetry columns and bookkeeping fields are carried in addition to that base schema. The canonical list in `features/schema_mapper.py` is:

```text
flow_id; flow_duration_ms; packet_count; byte_count;
forward_packet_count; backward_packet_count; forward_byte_count; backward_byte_count;
packet_rate_pps; byte_rate_bps; flow_start_time; flow_end_time;
ether_type; vlan_present; vlan_priority; broadcast_frame; multicast_frame;
ip_version; ttl; dscp; ecn; ip_packet_length; fragmented; ip_header_length; hop_limit;
transport_protocol; source_port; destination_port;
tcp_syn_count; tcp_ack_count; tcp_fin_count; tcp_rst_count; tcp_window_size;
tcp_retransmissions; udp_packet_count;
mean_iat_ms; std_iat_ms; min_iat_ms; max_iat_ms; forward_mean_iat_ms; backward_mean_iat_ms;
flow_active_time_ms; flow_idle_time_ms;
mean_packet_size; median_packet_size; min_packet_size; max_packet_size; std_packet_size;
variance_packet_size; packet_size_range; packet_size_skewness; packet_size_kurtosis;
coefficient_of_variation_packet_size;
end_to_end_latency_ms; jitter_ms; packet_loss_rate; throughput_mbps; goodput_mbps;
bandwidth_utilization_pct; queueing_delay_ms; retransmission_rate; link_utilization_pct;
qos_satisfaction_score;
network_load_pct; cell_load_pct; active_users; device_type; mobility_state; time_of_day;
signal_strength_dbm; sinr_db; rsrp_dbm; rsrq_db; cqi;
network_slice_id; slice_resource_utilization_pct; radio_resource_blocks_used; handover_in_progress;
service_class; application_id; slice_type_label; priority_level; allocated_slice;
sla_satisfied; reward_score
```

Extra telemetry/bookkeeping fields include `queue_drops`, `ovs_bytes`, `active_flows`, `host_cpu_pct`, `host_mem_pct`, `p95_latency_ms`, `window_index`, `ue_host`, and `data_source`. Shape-specific extra fields may have a `shape_` prefix. Exact current feature lists and exclusions are in `registries/features.yaml` and `features/schema_mapper.py`.

### 7.4 Measurement definitions

- Endpoint captures use a 128-byte snap length. Packets are matched between sender and receiver using addresses/ports and protocol fields (IP ID, TCP sequence/ack and payload prefix; UDP payloads carry a sequence value).
- All endpoints share a host clock, so receiver timestamp minus sender timestamp estimates one-way transit in the emulation.
- A sample is one application flow in a five-second window. The data direction is the direction with more bytes.
- Throughput is delivered bytes/window; goodput excludes TCP retransmissions.
- `p95_latency_ms` is the 95th percentile of matched delivered packet delays; jitter uses mean absolute successive delay difference; packet loss is sent-but-not-received packets, excluding the final second still in flight.
- Queueing delay subtracts configured propagation floor from observed one-way delay.
- 5G monitor delay is RTT/2, jitter is successive probe RTT difference/2. It is not directly comparable with the packet-matched Mininet one-way delay.
- Measured and injected fields must remain distinct. Signal strength, SINR, CQI and similar “radio” values in Mininet are injected scenario metadata; there is no Mininet radio. Do not use them as measured radio observations.

### 7.5 ML leakage prevention

The classifier learns traffic shape, not labels disguised as features. It excludes service/application labels, slice type/priority, flow identifiers, UE identity, window index, data source, ports, DSCP, absolute timestamps, transport-protocol shortcut fields, scenario load/context, and injected radio fields. Traffic-shape inputs include packet sizes/timing/directions/bursts/TCP control behavior. QoS result fields are excluded from classifier inputs because they depend on the allocation being evaluated. This prevents the model from simply memorizing the configured application port or the scenario label.

## 8. SliceNet and service mapping

`classification/` contains two offline model families plus a runtime classifier:

- Random Forest on 31 traffic-shape features; used as the deployed classifier when it wins held-out evaluation.
- PyTorch 1D-CNN over the first 32 packets (signed size, log inter-arrival time and TCP control signals), fused with a shape feature vector.
- Online classification uses an early flow window (about one second) and can revisit a decision at a five-second window.

Evaluation uses held-out groups, per-class precision/recall/F1, confusion matrix, accuracy and abstention/accepted accuracy. A confidence threshold of 0.5 or nonfinite input causes abstention. A mixed UE initially retains its default UE class while more packets are gathered; after three abstentions the documented best-effort fallback pins to general and records the fallback. An untrained model raises `ModelNotTrained`; ground-truth labels are never returned as predictions.

Classification modes:

| Mode | Behavior / use |
|---|---|
| `host` | UE address maps to a service; default for single-service UE |
| `app` | Registry server/port mapping; oracle-style classification and used for some 3GPP baseline flows |
| `slicenet` | Host rules plus classifier for mixed-service UE |
| `slicenet_all` | Classifier for every flow; flows start best-effort/general until classified |

On Mininet, SliceNet decisions can install `tc flower` per-flow rules. The class counters feed directional demand, so classification affects the allocator through observed per-class traffic. It is not directly a policy that assigns bandwidth. The 5G classifier works on decapsulated flow capture at `ogstun`; its decisions map to inner GTP flow rules on N3 and inner-IP flow rules on the UPF downlink.

Known model limits: synthetic-to-measured zero-shot transfer is poor; education and general share web/TCP shapes; general live class accuracy is a weak point in the 5G test. A good macro-average does not mean every class or early-window decision is reliable.

## 9. Allocation, queues and safety

### 9.1 HTB arrangement

Each shaped direction uses an HTB root with a class per service and fq_codel leaves:

```text
root 1: htb, default general
└─ 1:1 rate C, ceil C
   ├─ 1:10 healthcare, HTB priority 1, fq_codel
   ├─ 1:20 education,  priority 2, fq_codel
   ├─ 1:30 agriculture, priority 3, fq_codel
   └─ 1:40 general,    priority 4, fq_codel
```

`rate` is the allocator's share; `ceil` allows unused capacity to be borrowed in work-conserving mode, or equals the allocation under strict caps. On Mininet the enforcement points are `s_rural-up` and `s_edge-down`; on 5G they are cell-site N3 uplink and `ogstun` downlink. The no-slicing baseline uses one queue (`pfifo`, limit 1000) at link capacity. OVS supports a Linux HTB queue backend in the dedicated OVS tests; do not assume every run used OVS.

On 5G, N3 packets are GTP-U encapsulated. Filters match inner source/destination/protocol/ports at fixed offsets (the encapsulation header is 44 bytes in this configuration). fq_codel would otherwise hash identical outer GTP headers and turn all slice traffic into one FIFO. The implementation creates inner-flow hash subqueues (ports) on uplink, reserves an ICMP subflow and catch-all, while downlink sees inner headers and needs no equivalent hash mapping. Uplink qdisc byte accounting adds 44-byte GTP overhead so capacity corresponds to user-plane rates.

### 9.2 Allocation families

`registries/schedulers.yaml` composes policy, allocator, class mode, context, healing and optional adaptation. Main entries:

| Scheduler | Composition / meaning |
|---|---|
| `proposed` | Demand-aware, context priority matrix, adaptive interval, healing constraints |
| `context_unaware` | Same demand-aware allocator but fixed normal-context matrix |
| `static_equal` | Fixed equal shares; no adaptation/healing |
| `proportional` | Proportional demand allocation; no healing |
| `tgpp` | Fixed URLLC/eMBB/mMTC technology-class shares; no adaptation/healing |
| `no_slicing` | One shared class; no policy or healing |
| `no_surplus` | Demand-aware allocation without surplus redistribution |
| `qos_aware` | Per-direction QoS-aware allocation, loss-based headroom, SLA queue profiles |
| `qos_adaptive` | QoS-aware plus next-tick reactive trigger and demand/queue/context prediction |
| `qos_blind` | QoS-aware rules with context hidden/fixed |
| `qos_reactive` | QoS-aware plus reactive replanning, no predictive scheduling |
| `qos_oracle` | Adds advance scripted timeline knowledge; upper-bound comparison only |
| `rl_cem`, `rl_ppo` | Earlier priority-multiplier CEM/PPO policy before demand-aware allocator |
| `rl_online` | Online CEM updates from verified live transitions; sequential runs share checkpoint |
| `rl_residual` | PPO bounded residual correction on QoS-aware rates |
| `rl_residual_safe` | Residual used only when safety gate accepts |
| `rl_residual_online` | Online CEM residual policy |
| `rl_residual_online_nolearn` | Same exploration/control with learning disabled |
| `closed_loop` | 5G controller runs rules; persistent QoS violation triggers bounded learned correction |

The exact registry entries are authoritative; tests and experiments may override individual properties. “Adaptive” means it can recompute on an event/decision interval, not that a policy necessarily produces an improved result.

### 9.3 Feasibility and overload

For each direction (d), capacity is (C_d), class demand is (q_{s,d}), and allocation is (x_{s,d}). A valid plan obeys (sum_s x_{s,d}le C_d), nonnegative finite rates and configured minimums where feasible. Demand-aware allocation distributes toward demand, then redistributes unused surplus (work conservation). QoS-aware allocation uses two directions independently, per-class SLA queue/loss state, overload regime and scenario degradation policy. There are feasible, mean-feasible and overload regimes; if demand is impossible to satisfy, the policy records which classes are degraded instead of claiming all SLAs are met.

Protection includes:

- healthcare/education/agriculture/general floors from `slices.yaml`;
- an anti-starvation guard for elastic traffic, anchored to design demand so starved TCP cannot make its own measured demand and guard collapse to zero;
- limits on learned corrections and total movement;
- valid-rate/capacity/safety validation before actuation;
- last-good plan retained if `tc` fails or read-back mismatches;
- explicit overload/degraded-class recording.

The queue loss feedback matters: fq_codel drops were initially invisible when only HTB class counters were read. Current telemetry includes leaf-qdisc drops/backlog and per-slice `slice_qos`; loss over SLA counts as a violation. TCP probe-up is only used when a standing queue exists, not for UDP/on-off sources, to avoid estimating burst peaks as sustained offered load.

## 10. Monitoring, failure handling and self-healing

### 10.1 Telemetry health

The monitor uses counter deltas, interface existence, probe freshness and command-poll status. A missing interface or stale probe is marked unhealthy, not mapped to zero traffic or zero delay. Demand estimation and failure detection skip bad telemetry ticks. Endpoint packet matching is the performance-analysis source for Mininet; probes and queue counters provide live controller feedback. OVS metrics are available only on OVS.

### 10.2 Failure state machine

The principal recovery states are NORMAL, ON_BACKUP and DEGRADED:

- Fiber cut or predicted sustained backhaul degradation can quarantine primary and activate backup.
- Core remains unreachable for the required ticks → DEGRADED and escalation.
- Primary returns only after far-end link/quality/OAM-style checks and hold-down; backup is disabled before primary is reactivated.
- After activation/fail-back, core-bound probes must succeed for two consecutive ticks for `recovery_verified`; if not verified within five ticks, escalate. DEGRADED always escalates.
- Recovery changes allocation constraints: core-bound classes are capped to backup capacity with headroom; if the core is unavailable, preserve their floors and use remaining local capacity for edge services.
- The emulation's OAM stand-in uses configured impairment/netem values; it is not an actual Y.1731 or BFD measurement.
- A core-switch failure has no alternate core path. Correct behavior is diagnose/escalate, not claim successful service restoration.

### 10.3 Detection and prediction

Reactive detectors use carrier/link events, sustained congestion, saturation, latency changes and reachability. The predictive path uses RTT trends for backhaul degradation and requires sustained core-bound queuing evidence; single drops/spikes were too noisy and caused false decisions in earlier iterations. Prediction/ramp logic can pre-plan against measured trends; only `qos_oracle` sees scripted future events, and it is an upper-bound baseline, never a deployed capability.

## 11. Reinforcement learning design

Learning has multiple generations in the code/configs; do not conflate them.

### 11.1 Earlier priority policies

- CEM is a contextual-bandit style policy; PPO is a sequential policy trained with stable-baselines3.
- These policies rescale the context priority matrix and then the normal allocator computes rates. The agent does not directly command arbitrary rates.
- Earlier state has 21 values: eight context one-hot values, four normalized class demands, four backlog values, four current allocations, and backup/degraded state.
- Action has four values in [-1, 1], converted to log10 multipliers in [0.1, 10].

### 11.2 Residual policies

- Direction-aware residual state v2 has 25 values, adding measured per-class loss and queue delay/SLA information.
- Residual action adjusts QoS-aware class rates by at most ±30%, then safety validator enforces feasibility, floors, starvation and movement limits.
- `rl_residual` uses simulator-trained PPO. `rl_residual_online` adds online CEM from accepted, verified network transitions. `closed_loop` only invokes RL on a persistent QoS breach in the 5G study.
- The exact policy wiring and current scheduler names are in `registries/schedulers.yaml`; observation/reward specifics are in `RL_DESIGN.md` and `docs/DEPLOYMENT_ARCHITECTURE.md`.

### 11.3 Reward and learning evidence

The shared reward is built from weighted demand satisfaction, SLA penalties, loss, starvation penalty, reallocation penalty and idle capacity penalty. One reward implementation is used for simulation and live loop. A live transition records state/action/reward/next-state; failed enforcement transitions are not learnable. Credit assignment uses the interval that elapsed under the prior action.

The sequential simulator carries backlog, models demand autocorrelation/context transitions, failures and work-conserving service. The direction-aware simulator includes burst/queue/CoDel features and is calibrated from live feedback. Training, validation and test seeds are separated. These choices address reproducibility and train/test leakage, but cannot erase simulator-to-network differences.

Observed simulator reward improvements do not establish live network improvement. Predeclared final live comparisons show residual RL statistically indistinguishable from the rules heuristic, and the 5G comparison finds no measurable RL benefit. The online-CEM positive result has a prior-checkpoint confound; a fresh-checkpoint post-hoc replication exists but should not be promoted as a predeclared confirmatory claim. Semantic RL state was studied and not adopted: it did not meet the predeclared advantage threshold.

## 12. Experiment and reproducibility design

### 12.1 Pipeline

`run_pipeline.py` has modes `unit`, `synthetic`, `mininet`, `rl`, `full`, and 5G-related workflow. It fails early when prerequisites are missing and writes a stage manifest with commands, exit codes, durations, code/model fingerprints, dataset manifests and environment. A failed stage stops the pipeline. Matrix runs record code/model fingerprint; stale runs are listed and excluded rather than silently mixed into current comparisons. `--rerun-stale` archives stale artifacts and recomputes.

### 12.2 Experiment families

`configs/experiments/thesis.yaml` is the central declarative matrix. It includes:

- Main scheduler comparison: five contexts × eight schedulers × five seeds.
- Ablation: school/disaster × full, strict, no-surplus, no-AQM, no-context, oracle-demand × three seeds.
- Capacity sweep: 50/100/150 Mb/s; load sweep: 0.5/1/1.5×; proposed vs static; school/disaster; three seeds.
- Scalability: one/two/four UEs per service.
- Resilience: fiber cut, repeated cut, degradation, core-switch failure; full, reactive-only and no healing.
- Rural-day timeline, mixed-UE classification, online RL, calibration runs.
- Final predeclared `final_*` studies: fresh seeds 20–24; emergency, 50-Mb/s capacity, 1.5× load, context timelines, feasible cases, prediction/upper-bound, SliceNet all-flow, online RL and no-learn controls.
- Separate `dataset.yaml` collection: 6 scenarios × 3 seeds for measured classifier data.
- `reproduce_baseline.yaml`: reproduces prior contended settings on seeds 15–19.
- `posthoc_rl_online_fresh.yaml`: post-hoc fresh-checkpoint robustness study, not part of the predeclared primary plan.

Do not treat unit tests as experiments. Do not interpret synthetic expected outputs as measured results. Preserve raw results and record exact command/config/fingerprint for any new run.

### 12.3 Metrics and statistics

Common metrics include per-class satisfaction, latency/p95, jitter, packet loss, throughput/goodput, queue loss/delay, weighted utility, Jain fairness, utilization, allocation changes, SLA met share, MTTD/MTTR, longest service outage, lost packets, recovery verification, classifier metrics and RL transitions/reward. Class SLA share is the fraction of flow windows meeting application SLA requirements; 5G validation uses its specified class/window calculation. Main final comparisons are paired by condition and seed, use two-sided Wilcoxon signed-rank, mean difference with a 95% interval, rank-biserial effect, and Holm correction over the primary family. Follow each plan's exact definition; do not make post-hoc metric substitutions.

### 12.4 Result interpretation and status

- Measured RF macro F1 is around 0.947 on the held-out Mininet flow-window set; CNN is lower. Synthetic-only transfer is poor.
- QoS-aware allocation helps selected emergency healthcare outcomes, but its aggregate effect is not significant in the final primary comparison and some lower-priority class outcomes regress.
- Context awareness is useful in an informative comparison for healthcare, but broad context-aware vs unaware utility benefit is not established; transient prediction/reaction benefits are unsupported.
- Healing reduces core-bound outage against no healing in emulation and passes dedicated OVS/5G checks for supported path failures.
- RL works as a connected mechanism and transition chain, but does not show a reliable live QoS improvement. Simulator results stay labeled as simulation.
- 5G-core 32-cell validation evaluates four classes × eight scenarios. Full-system results pass 23 of 32 cells at the 0.95 threshold; rules pass 26. Failures expose hard overload, topology and some classifier issues rather than being hidden.
- The 5G validation has simulated radio, one UE per slice, limited seeds and different latency measurement. It is not comparable directly to Mininet latency or evidence of radio slice scheduling.

For full current numeric findings consult `docs/TRACEABILITY.md`, `docs/thesis/results.md`, `docs/VALIDATION_32.md` and the matching CSVs/manifests. The project has experienced code updates since some frozen Mininet evaluations; verify fingerprints before asserting that a result was generated by the current checkout.

## 13. Build, run and inspect

### 13.1 Requirements

Linux, Python 3.12, Mininet 2.3/system libraries, `tc`, `ip`, `tcpdump`, `mnexec`, user namespaces or root; Open vSwitch for real OVS; Docker/Compose for 5G. Use `.venv/bin/python` consistently. In particular, plain `sudo python3` may not have project dependencies.

### 13.2 Common commands

```bash
make setup
.venv/bin/python run_pipeline.py --mode full --dry-run
.venv/bin/python run_pipeline.py --mode unit
.venv/bin/python run_pipeline.py --mode synthetic
.venv/bin/python run_pipeline.py --mode mininet
.venv/bin/python -m tests.integration.harness school 40 apply_qos=true
.venv/bin/python -m tests.integration.harness fiber_cut 45 apply_qos=true
sudo .venv/bin/python run_experiment.py --scenario disaster --duration 40 --apply-qos
docker compose -f deployment/5g/docker-compose.yml up -d --build
.venv/bin/python deployment/5g/run_5g.py --scenario disaster --scheduler qos_adaptive --classification host
docker compose -f deployment/5g/docker-compose.yml down
```

The full commands and troubleshooting are in `docs/EXECUTION_GUIDE.md` and `README.md`. Real OVS runs require root and cleanup after interruption (`make clean-net`). The 160-run 5G validation takes hours; stop other workloads and use documented resume/void-run rules.

### 13.3 Run artifacts

Typical `results/runs/<run_id>/` contains:

- `summary.json`: configuration, allocations, per-slice KPIs, SLA and healing summary, transitions/classification where applicable;
- `dataset.csv`, optionally `sequences.npz`: stamped measured windows and packet sequences;
- `feedback.csv`: per-tick allocation, demand, throughput, RTT/reward terms;
- `slice_monitor.csv`: per-tick per-slice SLA status;
- `rl_transitions.jsonl`: observed live transitions, when applicable;
- `validation_report.txt`: contract/quality validation.

5G artifacts are in `results/5g/`; aggregate tables in `results/tables/`; pipeline manifests in `results/pipeline/` or `results/evidence/`. Packet captures are deleted after extraction by default to avoid filling disk; preserving captures is opt-in. The pipeline checks free disk space.

## 14. What is tested, what is evaluated, what is not implemented

| Capability | Implementation/evidence state | Important limit |
|---|---|---|
| Seeded synthetic data + schema contract | Implemented and tested | Synthetic realism is not ground-truth rural traffic validation |
| Mininet topology, traffic and endpoint telemetry | Implemented and integration-tested | Emulation and one principal contention bottleneck |
| OVS actuation | Implemented and separately validated | Dedicated subset; do not imply every run used OVS |
| Open5GS/UERANSIM core/user-plane loop | Implemented and exercised across 160 runs | Simulated radio; no RAN resource control |
| SliceNet RF/CNN training and flow mapping | Implemented, measured evaluation and in-loop evaluation exist | Domain transfer/class balance/confusion constraints remain |
| Context-aware demand/QoS allocation | Implemented and evaluated | Context benefit is specific; overload trade-offs are real |
| Safety-gated rate actuation and read-back | Implemented and extensively tested | Linux HTB/OVS operations, not vendor production API |
| Self-healing for backhaul/fiber | Implemented and evaluated with verification | OAM is emulated; core-switch failure cannot be healed without alternate route |
| RL CEM/PPO/residual/online paths | Implemented, trained/tested in simulator, connected in some live studies | No robust live network advantage established; online samples/checkpoint caveat |
| Radio slicing / O-RAN RIC / E2/A1 | Not implemented | No RAN scheduler or radio telemetry/control |
| 5G core policy integration | Not implemented | No PCF/SMF/NEF runtime policy updates |
| Real rural deployment / trace-based workloads | Not available | No field site or real rural traffic trace validation |
| Admission control | Not implemented | System allocates among active configured services |
| SQL database | Not implemented in canonical path | Files and manifests are the storage model |

## 15. Known design trade-offs and why they exist

1. **Service-centric slices rather than only technology-centric slices.** The research question is protecting local services; URLLC/eMBB/mMTC remain a comparison baseline. Applications can share a technology label but differ in social importance.
2. **A single controlled bottleneck.** This isolates resource allocation effects and supports repeatable comparisons. It is less realistic than a multi-cell, radio/channel/backhaul model.
3. **Demand + floors + surplus borrowing.** The allocator avoids wasting unused class capacity and reduces starvation, while still recognizing infeasible demand. Floors are protected only when physically feasible.
4. **Work-conserving by default.** Unused capacity can be borrowed; strict caps are an ablation. This tests whether isolation at configured rate wastes shared resources.
5. **Per-direction accounting in QoS-aware mode.** Uplink and downlink have independent full-duplex capacity; combining them into one demand total would misstate feasibility.
6. **Measured queues and loss in the reward.** Earlier counters missed fq_codel drops, so the current loop includes leaf-drop/queue metrics. Without these, low reported loss could be a measurement bug.
7. **Kernel read-back and last-good allocation.** Command success alone does not prove active shaping; read-back makes control actions auditable and safe.
8. **Classifier abstention and no oracle labels.** Early or invalid traffic may be ambiguous; deferring/fallback is safer than silently leaking ground truth into predictions.
9. **Paired, seeded, fingerprinted studies.** These control run variation and stale-result contamination. Five seeds are still limited and confidence intervals can be wide.
10. **Explicit negative results.** A component is retained when useful as a research comparison, even if the intended performance claim fails. This is why RL/prediction are discussed as unsupported where appropriate.
11. **Transport control instead of pretending radio control.** Available APIs in the testbed control Linux queues; the project places the loop at MEC/UPF and reports that boundary honestly.

## 16. Naming and vocabulary

- **CARS-SF:** whole framework.
- **RSNSD:** Rural Service-aware Network Slice Dataset; v1 synthetic bootstrap, with shared v2.0 contract across synthetic/measured sources.
- **SliceNet:** this repository's flow-shape service classifier; name also appears in external research, which is distinct.
- **Slice:** in the proposed system, a service class with an HTB queue and SLA profile. In `tgpp`, slice refers to URLLC/eMBB/mMTC baseline grouping.
- **Context:** operating situation/calendar/alert/override used to choose priorities and degradation policy. `network_load_pct` is metadata, not the same as measured utilization.
- **Demand:** measured/estimated traffic per class and direction, with configured design priors during estimator warm-up.
- **SLA share:** fraction of relevant flow windows that satisfy the configured app/class criteria, not a universal availability guarantee.
- **Self-healing:** the supported failover/verification state machine. It does not mean every failure can be repaired automatically.
- **RL:** optional policy component. It acts within rule allocator constraints; it is not the whole controller and has no demonstrated live QoS advantage in the cited final evaluations.
- **5G validation:** real core/user plane with simulated radio. Avoid “real 5G radio test.”

## 17. If you are using this file as an AI context prompt

When asked to change, explain or evaluate this repository:

1. Read this guide and then inspect the specific source/config files relevant to the request.
2. Confirm current behavior in code rather than inferring from class names, comments or old proposal documents.
3. Keep the distinction between configured design priors, generated synthetic records, measured emulation, and 5G-core testbed data.
4. Check run fingerprints and evaluation plans before quoting a result.
5. Preserve limitations: no radio scheduling, no production core policy update, no physical rural deployment, and no proven live RL benefit.
6. Do not alter workload/configuration solely to make a desired result appear. Report missing dependencies and failed runs.
7. Use `docs/TRACEABILITY.md` for claim→implementation→test→metric→result paths and `docs/EXECUTION_GUIDE.md` for exact commands.
8. If this guide conflicts with current code, update the guide after confirming the code and explain what changed.

## 18. Source map for deeper reading

| Question | Start here |
|---|---|
| What actually runs? | `ARCHITECTURE.md`, `docs/RUNTIME_PATH.md`, `core/orchestrator.py`, `core/controller.py` |
| What interfaces connect stages? | `core/interfaces.py`, `core/config.py` |
| How is the network built? | `topology/rural_topology.py`, `spec.md`, `deployment/5g/stack5g.py` |
| What are the active design values? | `registries/` |
| What is the exact dataset schema? | `features/schema_mapper.py`, `features/contract.py`, `registries/features.yaml` |
| How are features measured? | `features/packet_capture.py`, `features/extractor.py`, `features/shape.py`, `telemetry/collector.py` |
| How do class rates get chosen/applied? | `slicing/allocators.py`, `directions.py`, `safety.py`, `qos_enforcer.py` |
| What does learning observe and optimize? | `RL_DESIGN.md`, `scheduler/reward.py`, `scheduler/env_seq.py`, `scheduler/env_dir.py`, `scheduler/transitions.py` |
| How does recovery work? | `self_healing/`, `topology/rural_topology.py`, `docs/DEPLOYMENT_ARCHITECTURE.md` |
| Which experiment produced a number? | `configs/experiments/`, `docs/thesis/final_evaluation_plan.md`, `docs/TRACEABILITY.md`, `results/` |
| How is 5G exercised? | `spec.md`, `deployment/5g/docker-compose.yml`, `deployment/5g/run_5g.py`, `docs/VALIDATION_32.md` |
| What has been fixed and what remains weak? | `docs/AUDIT.md`, `docs/TRACEABILITY.md`, `docs/VALIDATION_32.md` |

