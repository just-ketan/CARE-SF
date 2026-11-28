# CARS-SF journal paper

Two-column IEEE journal format (IEEEtran), 24 pages.

    paper/
      main.tex              preamble and section order
      sections/*.tex        abstract, introduction, related work and gaps,
                            methodology (3 files), evaluation (2 files), conclusion
      figures/*.tex         TikZ / PGFPlots source for every figure
      data/*.csv            plot data, generated from results/ by scripts/extract_data.py
      scripts/extract_data.py
      references.bib
      EVIDENCE_MAP.md       claim-to-source map
      VERIFICATION_NOTES.md corrections to the short paper; items not fully verified

Build (from paper/):

    ../.venv/bin/python scripts/extract_data.py   # optional: regenerate plot data
    latexmk -pdf main.tex

Naming: the paper uses research names for schedulers (e.g. "DCH" for the earlier
demand-context heuristic, "QoS-adaptive"); EVIDENCE_MAP.md maps them to the result-table names.
