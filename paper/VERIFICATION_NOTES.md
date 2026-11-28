# Verification notes

## Corrections relative to the original short paper (`output.pdf`)

1. **5G bottleneck capacity.** The original says the 160-run 5G study used a 10 Mb/s UPF bottleneck. The validation plan, report and spec all say 100 Mb/s on the N3 link each way. The 10 Mb/s bottleneck belongs to an earlier 3-seed 5G study. The extended paper reports both, correctly labelled.
2. **"0.935 vs 0.919" mean class SLA.** These figures come from contended round v4 (seeds 15–19), not from the predeclared final evaluation. The final evaluation (seeds 20–24) gives **0.932 (proposed) vs 0.914 (qos_adaptive)**, which the extended paper uses.
3. **Bibliography metadata.** The old `references.bib` had wrong author first names for Zhang et al. (Haijun, not Hang) and Ordonez-Lucena et al. (Diego Lopez, Javier Lorca, Jesus Folgueira). It also gave the SliceNet second author as "C. M. Manoj"; the paper PDF gives "Manoj Kumar. CM". These are fixed. McKeown et al. (OpenFlow) was dropped: it did not support the sentence it was attached to.

## Claims not fully verified, or needing the author's attention

1. **Author affiliation.** The repository does not record the department or institution name. The title footnote holds only the e-mail address and a placeholder.
2. **Host hardware.** CPU, memory and core counts are not in any run manifest, so the paper says they were not recorded.
3. **Measured window count.** `docs/thesis/results.md` and the classifier metrics give 4,697 windows. `docs/EVALUATION_REPORT.md` §4 says 4,662. The paper uses 4,697, which matches the train/test split (3,490 + 1,207).
4. **Post-hoc online-RL replication.** No aggregate table exists for it. The paper's figures (0.969/0.878 against 0.920/0.874) are means computed from per-run values in `results/tables/runs.csv`. They are labelled descriptive and post hoc.
5. **OVS validation numbers** (0.50→0.74→0.86, 0.65→0.93→0.98, 0.15 s outage, 0 false failovers) come from the summary documents. I did not recompute them from `results/runs/ovs_*`.
6. **Stale fingerprints.** `spec.md` notes that code changes after the frozen Mininet evaluation make those runs stale by fingerprint. The paper reports this as a threat to validity; nothing was rerun.
7. **References checked from memory of standard bibliographic data, not by live lookup:** Wilcoxon (1945), Holm (1979), Breiman (2001), Schulman et al. (PPO, 2017), de Boer et al. (2005), Garcia and Fernández (2015), Holt (2004), Nichols and Jacobson (2012), Moore and Zuev (2005), Nguyen and Armitage (2008), Wang et al. (2017), Kaufman et al. (2012), Mao et al. (2016), Lantz et al. (2010), RFC 3550/5880/8289/8290, ITU-T G.8013/Y.1731, 3GPP TS 23.501. These are well-known works. Check their DOIs and page numbers once more before submission.
8. **Undiagnosed 5G cells.** The three 5G cells that fail only with SliceNet in the loop have no diagnosed cause. The paper says so.
