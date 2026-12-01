# Mixed-effects logistic fits for the primary analysis (protokoll 9.2-9.4).
#
#   Rscript analysis/primary_glmm.R spec.json out.json
#
# spec.json: {"fits": [{"id": str, "data": csv path, "formula": str,
#                       "factors": {column: reference level}}]}
# Every fit: lme4::glmer(binomial), bobyqa (9.2). For each fit the output has
# the fixed-effect table, the convergence messages and isSingular(), so that
# the caller can apply the pre-registered fallback rule (GEE, 9.2) itself.
# No decision is taken here.

suppressPackageStartupMessages({
  library(lme4)
  library(jsonlite)
})

args <- commandArgs(trailingOnly = TRUE)
spec <- fromJSON(args[1], simplifyVector = FALSE)
cache <- list()

fit_one <- function(f) {
  if (is.null(cache[[f$data]])) {
    cache[[f$data]] <<- read.csv(f$data, stringsAsFactors = FALSE, check.names = FALSE)
  }
  d <- cache[[f$data]]
  for (col in names(f$factors)) {
    d[[col]] <- relevel(factor(d[[col]]), ref = f$factors[[col]])
  }
  warns <- character()
  fit <- withCallingHandlers(
    tryCatch(
      glmer(as.formula(f$formula), data = d, family = binomial,
            nAGQ = if (is.null(f$nAGQ)) 1 else f$nAGQ,  # 1 (Laplace) unless the power
            # simulation asks for 0 (9.7, D-74); the confirmatory analysis never does
            control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))),
      error = function(e) e
    ),
    warning = function(w) {
      warns <<- c(warns, conditionMessage(w))
      invokeRestart("muffleWarning")
    }
  )
  if (inherits(fit, "error")) {
    return(list(id = f$id, ok = FALSE, error = conditionMessage(fit), warnings = as.list(warns)))
  }
  cf <- summary(fit)$coefficients
  conv <- unlist(fit@optinfo$conv$lme4$messages)
  ll <- logLik(fit)  # ML (glmer has no REML); for the 9.5 likelihood-ratio tests
  list(
    id = f$id, ok = TRUE, formula = f$formula,
    n = nrow(d),
    loglik = as.numeric(ll), loglik_df = as.integer(attr(ll, "df")),
    coef = lapply(setNames(seq_len(nrow(cf)), rownames(cf)), function(i)
      list(estimate = unname(cf[i, 1]), se = unname(cf[i, 2]), z = unname(cf[i, 3]))),
    singular = isSingular(fit),
    optimizer_code = fit@optinfo$conv$opt,
    conv_messages = as.list(if (is.null(conv)) character() else conv),
    warnings = as.list(warns),
    varcorr = lapply(VarCorr(fit), function(v) unname(attr(v, "stddev")))
  )
}

out <- list(
  versions = list(R = R.version.string,
                  lme4 = as.character(packageVersion("lme4")),
                  Matrix = as.character(packageVersion("Matrix"))),
  fits = lapply(spec$fits, fit_one)
)
write(toJSON(out, auto_unbox = TRUE, digits = NA, null = "null"), args[2])
