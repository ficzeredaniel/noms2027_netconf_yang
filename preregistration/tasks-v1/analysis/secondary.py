"""Pre-registered secondary analyses (protokoll 9.5): heterogeneity and
self-preference. Not confirmatory: no verdicts, two-sided tests; the
operational choices are listed in D-79.

Heterogeneity: likelihood-ratio test of the model x mechanism (H1a, H1b, H2)
and model x condition (H3, H4) interaction, comparing the primary main fit
with its interaction fit (both glmer, Laplace ML; analysis.primary fits
them, nothing is refitted here).

Self-preference (D-28, D-41): indicator same_family = the family of the
measured model equals the family that wrote the intent. Its effect on
  - strict success: C0 and C3 runs (independent calls; C5/R branch from the
    C3 round 0), success ~ same_family + c3 + model + gen_family + RE;
  - node error: the H1 node set (C3 round 0, primary nodes) with the H1
    covariates + same_family.
Same fallback rule as the primary fits (9.2: GEE if glmer fails or is
singular). The open-weight model has no own-family intents: indicator 0.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import pandas as pd
from scipy.stats import chi2

from analysis import primary as P

HETEROGENEITY = {"H1a": "model x ns_switch", "H1b": "model x xmod_boundary",
                 "H2": "model x identityref", "H3": "model x condition (C3 vs C0)",
                 "H4": "model x condition (C5 vs R)"}
# Intent generators (protokoll 5.5; D-28, the OpenAI side: GPT-5.6 Sol).
GENERATORS = {"openai": "gpt-5.6-sol", "anthropic": "claude-sonnet-5-5"}
SEED_DESCRIPTIVE = 20261209


def family_of(model_id: str) -> str | None:
    """Model family by id (D-41): OpenAI (gpt-*, openai/*), Anthropic
    (claude-*); anything else (e.g. DeepSeek) has no intent-writing family."""
    m = model_id.lower()
    if m.startswith(("gpt-", "openai/")):
        return "openai"
    if m.startswith("claude-"):
        return "anthropic"
    return None


def lrt(main: dict[str, Any] | None, inter: dict[str, Any] | None) -> dict[str, Any]:
    """LRT of nested glmer fits (D-79: both must have converged; a singular
    fit is still an ML fit and is used, flagged)."""
    if inter is None:
        return {"untestable": "no interaction fit (a single model)"}
    for name, f in (("main", main), ("interaction", inter)):
        if f is None or f.get("loglik") is None:
            return {"untestable": f"{name} fit has no log-likelihood"}
        if f["failed"]:
            return {"untestable": f"{name} fit failed: {f['failed']}"}
    stat = 2 * (inter["loglik"] - main["loglik"])
    df = int(inter["df"] - main["df"])
    if df <= 0:
        return {"untestable": f"non-positive df difference ({df})"}
    # tiny negative values are optimizer noise between nested fits
    stat = max(stat, 0.0)
    return {"chi2": stat, "df": df, "p": float(chi2.sf(stat, df)),
            "singular": {"main": main.get("singular"), "interaction": inter.get("singular")}}


def heterogeneity(hyp: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for h, label in HETEROGENEITY.items():
        r = hyp.get(h, {})
        if "untestable" in r or "lrt_fits" not in r:
            out[h] = {"term": label, "untestable": r.get("untestable", "no primary fit")}
            continue
        out[h] = {"term": label, **lrt(r["lrt_fits"]["main"], r["lrt_fits"]["interaction"])}
    pv = {h: x["p"] for h, x in out.items() if "p" in x}
    hl = P.holm(pv) if pv else {}
    for h in out:  # supplementary: Holm within the heterogeneity family (D-79)
        out[h]["p_holm_within_family"] = hl.get(h, {}).get("p_holm")
    return out


def with_same_family(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["same_family"] = [int(family_of(m) is not None and family_of(m) == g)
                        for m, g in zip(d.model, d.gen_family, strict=True)]
    return d


def _two_sided(est: float, se: float) -> dict[str, Any]:
    z = est / se
    return {"estimate": est, "se": se, "z": z, "p": float(math.erfc(abs(z) / math.sqrt(2))),
            "odds_ratio": math.exp(est),
            "or_ci95": [math.exp(est - 1.959964 * se), math.exp(est + 1.959964 * se)]}


def self_preference_data(runs: pd.DataFrame, nodes: pd.DataFrame
                         ) -> dict[str, tuple[pd.DataFrame, str, list[str]]]:
    out = {}
    r = runs[runs.condition.isin(["C0", "C3"])].copy() if len(runs) else runs
    if len(r):
        r["c3"] = (r.condition == "C3").astype(int)
        out["success"] = (with_same_family(r), "success",
                          ["same_family", "c3", *P.RUN_COVARIATES])
    if len(nodes):
        n = with_same_family(nodes[nodes.primary == 1])
        out["node_error"] = (n, "error", ["same_family", *P.NODE_COVARIATES])
    return out


def self_preference(runs: pd.DataFrame, nodes: pd.DataFrame, workdir: Path) -> dict[str, Any]:
    data = self_preference_data(runs, nodes)
    prepared, fits, out = {}, [], {}
    for k, (d, y, cand) in data.items():
        if d.same_family.nunique() < 2:
            out[k] = {"untestable": "same_family is constant"}
            continue
        terms, dropped = P._varying(d, cand)
        csv = workdir / f"selfpref-{k}.csv"
        d.to_csv(csv, index=False)
        prepared[k] = (d, y, terms, dropped)
        fits.append({"id": k, "data": str(csv), "formula": P.glmm_formula(y, terms, d),
                     "factors": P._factors(d, terms)})
    by_id = {f["id"]: f for f in P.run_r(fits)["fits"]} if fits else {}
    for k, (d, y, terms, dropped) in prepared.items():
        fit = by_id[k]
        reason = P.glmm_failed(fit, singular_counts=True)
        if reason is None:
            method, coef = "glmer", fit["coef"]["same_family"]
        else:
            method, coef = "gee", P.gee_fit(d, y, terms)["coef"]["same_family"]
        ok = (math.isfinite(coef["estimate"]) and math.isfinite(coef["se"]) and coef["se"] > 0
              and P.determinable(d, "same_family", y))
        out[k] = {"method": method, "glmer_fallback_reason": reason,
                  "formula": P.glmm_formula(y, terms, d), "dropped_constant_terms": dropped,
                  "n": len(d), "tasks": int(d.task.nunique()),
                  "estimation_failed": not ok,
                  **(_two_sided(coef["estimate"], coef["se"]) if ok else {})}
    return out


def descriptive(runs: pd.DataFrame) -> dict[str, Any]:
    """Strict success per model x intent family x condition (task-cluster
    bootstrap CI), the table behind the self-preference estimate."""
    out = {}
    for (m, g, c), d in runs.groupby(["model", "gen_family", "condition"]):
        out[f"{m}|{g}|{c}"] = P.rate_ci(d, "success", P.B_METRICS, SEED_DESCRIPTIVE)
    return out


def same_model_case(models: list[str]) -> dict[str, Any]:
    """9.5: a measured model that also wrote intents is reported separately."""
    hit = {f: g for f, g in GENERATORS.items() if g in set(models)}
    return {"generators": GENERATORS, "measured_models_that_wrote_intents": hit,
            "note": "does not arise" if not hit else "report these cells separately"}


def analyse_secondary(runs: pd.DataFrame, nodes: pd.DataFrame, hyp: dict[str, Any],
                      workdir: Path) -> dict[str, Any]:
    models = sorted(set(runs.model) | (set(nodes.model) if len(nodes) else set()))
    return {
        "heterogeneity": heterogeneity(hyp),
        "self_preference": self_preference(runs, nodes, workdir),
        "self_preference_descriptive": descriptive(runs) if len(runs) else {},
        "families": {m: family_of(m) for m in models},
        "same_model_case": same_model_case(models),
    }
