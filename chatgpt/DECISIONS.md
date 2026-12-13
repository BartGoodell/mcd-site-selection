# Working decisions for this evidence snapshot

This file summarizes the current analytical design. Source decision logs are preserved under data/input and reference/claude, including historical proposals that remain unvalidated.

## Established analytical design

- Primary market screen: no neighboring-store-count predictors.
- Neighboring-store model: conditional network cross-check.
- Three miles: area-level overlap review flag, not automatic exclusion or parcel-level distance.
- Cross-model agreement: use shared, explicitly defined thresholds rather than top-20 membership. Thresholds remain open.
- Food/lodging sensitivity: completed for ChatGPT models; fixed-settings control and nested reselection both included. Leading primary shortlist retains 18/20.
- Food/lodging effects: remaining aggregate jobs can still reflect restaurant employment. No blanket causal claim.
- Original Claude predictions: independently re-scored and matched; its newer sensitivity files are not available in this snapshot.
- Deliverable: areas to investigate and review actions, followed by local/property/financial diligence.

## Recommended presentation

- Keep market priority and restaurant-format review separate.
- Use an urban-format review flag based on contextual indicators, pending an explicit rule; do not automatically remove dense urban markets.
- Keep full/no-food predictions and large sensitivity shifts visible.
- Route candidates to market validation, customer-overlap review, or data-resolution work.

## Open before freezing tiers

- Define and justify count-gap thresholds and the exact shared-model rule.
- Validate any proposed probability measure; Poisson tails are not probabilities of luck, unmet demand, or successful openings.
- Define urban-format review criteria and audit cases near thresholds.
- Validate shortlists against an authoritative inventory and boundary/catchment checks.
- Choose a shortlist size for review capacity, without tuning cutoffs to preferred market names.
- Incorporate Claude's newer sensitivity/figures/analysis once supplied.
- Select software licensing before any public release; preserve data-source attribution separately.
