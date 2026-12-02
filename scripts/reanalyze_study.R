#!/usr/bin/env Rscript
# Exploratory reliance analysis with at least one opened agent detail per trial.
# Raw records and the original no-opening-filter scores remain unchanged.
suppressPackageStartupMessages({
  library(jsonlite)
  library(dplyr)
  library(tidyr)
  library(lme4)
  library(emmeans)
  library(ggplot2)
  library(grid)
})
options(contrasts = c("contr.treatment", "contr.poly"))
set.seed(17112026)
args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grepl("^--file=", args)])
root <- normalizePath(file.path(dirname(script), ".."))
out <- file.path(root, "analysis", "filtered-study")
figures <- file.path(out, "figures")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
dir.create(figures, recursive = TRUE, showWarnings = FALSE)
d <- read.csv(file.path(root, "raw", "main_trials.csv"), stringsAsFactors = FALSE)
d <- d[tolower(as.character(d$included_in_analysis)) == "true", ]
stopifnot(nrow(d) == 2200L, length(unique(d$session)) == 55L)
d$opened <- vapply(d$detail_events, function(x) any(fromJSON(x)$open), logical(1))
d$agreement <- as.integer(d$initial_answer == d$recommendation)
d$appropriate <- as.integer(d$final_answer == d$ground_truth)
d$switch <- as.integer(d$initial_answer != d$final_answer)
d$initial_correct <- as.integer(d$initial_answer == d$ground_truth)
d$measure <- factor(ifelse(d$initial_correct == 1, "RSR", "RAIR"), c("RAIR", "RSR"))
d$op <- factor(d$condition, c("subagents", "team"))
d$block <- factor(d$block, c(1, 2))
d$within_block <- (d$position - 1) %% 20 + 1
d$position_scaled <- (d$within_block - 10.5) / 10
d$vote <- factor(ifelse(is.na(d$dissenter), "all_agree", "one_disagrees"),
                 c("all_agree", "one_disagrees"))
sessions <- read.csv(file.path(root, "raw", "sessions.csv"), stringsAsFactors = FALSE)
d$order <- factor(sessions$condition_order[match(d$session, sessions$session)],
                  c("subagents-first", "team-first"))
eligible_all <- d[d$agreement == 0, ]
eligible <- eligible_all[eligible_all$opened, ]
agreement_open <- d[d$agreement == 1 & d$opened, ]
stopifnot(nrow(eligible_all) == 964L, nrow(eligible) == 489L,
          nrow(agreement_open) == 348L)

desc <- function(x) {
  x <- x[is.finite(x)]
  n <- length(x)
  se <- sd(x) / sqrt(n)
  list(n = n, mean = mean(x), sd = sd(x),
       low = mean(x) - qt(.975, n - 1) * se,
       high = mean(x) + qt(.975, n - 1) * se)
}
test <- function(x, alternative = "less") {
  x <- x[is.finite(x)]
  z <- t.test(x, mu = 0, alternative = alternative)
  c(desc(x), list(t = unname(z$statistic), df = unname(z$parameter), p = z$p.value,
                 dz = mean(x) / sd(x), lower_one_sided_95 =
                   mean(x) - qt(.95, length(x) - 1) * sd(x) / sqrt(length(x))))
}
scores_for <- function(rows) {
  long <- rows %>% group_by(session, condition, measure) %>%
    summarise(eligible = n(), correct = sum(appropriate), value = mean(appropriate), .groups = "drop")
  long <- expand_grid(session = sort(unique(d$session)), condition = c("subagents", "team"),
                      measure = c("RSR", "RAIR")) %>%
    left_join(mutate(long, measure = as.character(measure)), by = c("session", "condition", "measure"))
  long$eligible[is.na(long$eligible)] <- 0L
  long$correct[is.na(long$correct)] <- 0L
  wide <- long %>% select(session, condition, measure, value) %>%
    pivot_wider(names_from = c(measure, condition), values_from = value)
  wide <- wide %>% mutate(d_rsr = RSR_team - RSR_subagents,
                         d_rair = RAIR_team - RAIR_subagents, D = d_rsr - d_rair)
  list(long = long, wide = wide)
}
s <- scores_for(eligible)
baseline <- scores_for(eligible_all)
write.csv(s$long, file.path(out, "participant_scores_long.csv"), row.names = FALSE, na = "")
write.csv(s$wide, file.path(out, "participant_scores.csv"), row.names = FALSE, na = "")
write.csv(eligible %>% select(session, condition, block, position, item_id, measure, appropriate, switch, vote),
          file.path(out, "eligible_trials.csv"), row.names = FALSE)
stopifnot(sum(is.finite(s$wide$d_rsr)) == 34L, sum(is.finite(s$wide$d_rair)) == 37L,
          sum(is.finite(s$wide$D)) == 31L)
stopifnot(abs(test(baseline$wide$d_rsr)$p - .4638) < .0001,
          abs(test(baseline$wide$D)$p - .6616) < .0001)

summaries <- s$long %>% filter(is.finite(value)) %>% group_by(measure, condition) %>%
  summarise(n = n(), trials = sum(eligible), mean = mean(value), sd = sd(value),
            eligible_mean = mean(eligible), eligible_sd = sd(eligible),
            eligible_min = min(eligible), eligible_max = max(eligible),
            one_or_two = sum(eligible <= 2), .groups = "drop") %>%
  mutate(low = mean - qt(.975, n - 1) * sd / sqrt(n),
         high = mean + qt(.975, n - 1) * sd / sqrt(n))
write.csv(summaries, file.path(out, "score_summary.csv"), row.names = FALSE)
shapiro <- function(x) {
  z <- shapiro.test(x[is.finite(x)])
  list(W = unname(z$statistic), p = z$p.value)
}
wilcox <- function(x) {
  x <- round(x[is.finite(x)], 12)
  z <- wilcox.test(x, alternative = "less", exact = FALSE, correct = TRUE)
  list(V = unname(z$statistic), p = z$p.value, nonzero = sum(x != 0))
}
direction <- function(x) c(lower = sum(x < -1e-12, na.rm = TRUE),
                           higher = sum(x > 1e-12, na.rm = TRUE),
                           same = sum(abs(x) < 1e-12, na.rm = TRUE))
cor_rows <- s$wide[complete.cases(s$wide[, c("RSR_subagents", "RSR_team", "RAIR_subagents", "RAIR_team")]), ]
correlation <- cor.test(rowMeans(cor_rows[, c("RSR_subagents", "RSR_team")]),
                        rowMeans(cor_rows[, c("RAIR_subagents", "RAIR_team")]))
block_scores <- eligible %>% group_by(session, block, measure) %>%
  summarise(value = mean(appropriate), .groups = "drop") %>%
  pivot_wider(names_from = block, values_from = value, names_prefix = "block")
block_stats <- lapply(c("RSR", "RAIR"), function(m) {
  z <- block_scores[block_scores$measure == m & complete.cases(block_scores[, c("block1", "block2")]), ]
  c(test(z$block2 - z$block1, "two.sided"), list(first = mean(z$block1), second = mean(z$block2)))
})
names(block_stats) <- c("RSR", "RAIR")
order_scores <- s$wide %>% left_join(sessions[, c("session", "condition_order")], by = "session")
order_values <- split(order_scores$d_rsr, order_scores$condition_order)
order_values <- lapply(order_values, function(x) x[is.finite(x)])
order_test <- t.test(order_values[["subagents-first"]], order_values[["team-first"]], var.equal = TRUE)
around_check <- eligible %>% filter(within_block >= 5, within_block <= 12) %>%
  mutate(period = ifelse(within_block <= 8, "before", "after")) %>%
  group_by(session, period) %>% summarise(value = mean(switch), .groups = "drop") %>%
  pivot_wider(names_from = period, values_from = value)
around_check <- around_check[complete.cases(around_check), ]
curve <- eligible %>% mutate(bin = (position - 1) %/% 4, x = bin * 4 + 2.5) %>%
  group_by(bin, x, condition) %>% summarise(n = n(), switched = sum(switch), rate = mean(switch), .groups = "drop")
# Wilson intervals for the trial-weighted descriptive curve.
curve <- curve %>% mutate(center = (rate + 1.96^2 / (2*n)) / (1 + 1.96^2/n),
                         half = 1.96 * sqrt(rate * (1-rate)/n + 1.96^2/(4*n^2)) / (1 + 1.96^2/n),
                         low = center - half, high = center + half)
write.csv(curve, file.path(out, "switching_curve.csv"), row.names = FALSE)

control <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 200000))
models <- list()
fit <- function(name, formula, rows) {
  cat("Fitting", name, "with", nrow(rows), "trials\n")
  model <- glmer(formula, data = rows, family = binomial, control = control)
  models[[name]] <<- model
  model
}
re <- " + (1|session) + (1|item_id)"
primary <- fit("primary", as.formula(paste0("appropriate ~ op * measure + order + position_scaled", re)), eligible)
primary_simple <- fit("primary_simple", as.formula(paste0("appropriate ~ op * measure", re)), eligible)
switching <- fit("switching", as.formula(paste0("switch ~ op + measure + block + position_scaled", re)), eligible)
switching_interactions <- fit("switching_interactions", as.formula(paste0("switch ~ op * (block + position_scaled) + measure", re)), eligible)
vote_model <- fit("vote", as.formula(paste0("switch ~ op * vote + measure * vote + block + position_scaled", re)), eligible)
vote_no_op <- fit("vote_no_op", as.formula(paste0("switch ~ op + measure * vote + block + position_scaled", re)), eligible)
vote_no_measure <- fit("vote_no_measure", as.formula(paste0("switch ~ op * vote + measure + vote + block + position_scaled", re)), eligible)
vote_full <- fit("vote_full", as.formula(paste0("switch ~ op * measure * vote + block + position_scaled", re)), eligible)
agreement_model <- fit("agreement", as.formula(paste0("switch ~ op + vote + block + position_scaled", re)), agreement_open)
agreement_interactions <- fit("agreement_interactions", as.formula(paste0("switch ~ op * vote + block + position_scaled", re)), agreement_open)
# Supplementary process analyses intentionally retain closed-detail trials.
opening_model <- fit("opening", as.formula(paste0("opened ~ op + block + position_scaled + agreement", re)), d)
opening_interactions <- fit("opening_interactions", as.formula(paste0("opened ~ op * (block + position_scaled) + agreement", re)), d)
detail_block <- fit("detail_block", as.formula(paste0("appropriate ~ op * measure + opened * block * measure", re)), eligible_all)
detail_block_reduced <- fit("detail_block_reduced", as.formula(paste0("appropriate ~ op * measure + opened * measure + block * measure", re)), eligible_all)
detail_base <- fit("detail_base", as.formula(paste0("appropriate ~ op * measure + opened * measure", re)), eligible_all)
detail_op <- fit("detail_op", as.formula(paste0("appropriate ~ op * opened * measure", re)), eligible_all)
switch_all_open <- fit("switch_all_open", as.formula(paste0("switch ~ op + measure + block + position_scaled + opened", re)), eligible_all)
lr <- function(a, b) {
  z <- anova(a, b, test = "Chisq")
  list(chisq = z$Chisq[2], df = z$Df[2], p = z$`Pr(>Chisq)`[2])
}
tidy_model <- function(model, name) {
  tab <- as.data.frame(coef(summary(model)))
  data.frame(model = name, term = rownames(tab), b = tab[, 1], se = tab[, 2],
             z = tab[, 3], p = tab[, 4], OR = exp(tab[, 1]),
             low = exp(tab[, 1] - 1.96 * tab[, 2]), high = exp(tab[, 1] + 1.96 * tab[, 2]),
             trials = nobs(model), participants = length(unique(model@frame$session)),
             items = length(unique(model@frame$item_id)), singular = isSingular(model))
}
fixed <- bind_rows(lapply(names(models), function(name) tidy_model(models[[name]], name)))
write.csv(fixed, file.path(out, "model_coefficients.csv"), row.names = FALSE)
random <- bind_rows(lapply(names(models), function(name) mutate(as.data.frame(VarCorr(models[[name]])), model = name)))
write.csv(random, file.path(out, "model_random_effects.csv"), row.names = FALSE)
primary_means <- emmeans(primary, ~ op | measure, type = "response")
primary_contrasts <- as.data.frame(summary(contrast(primary_means, "revpairwise"), infer = TRUE))
primary_probabilities <- as.data.frame(primary_means)
vote_probabilities <- as.data.frame(emmeans(vote_model, ~ op * vote | measure, type = "response"))
vote_contrasts <- as.data.frame(summary(contrast(emmeans(vote_model, ~ vote | measure), "revpairwise"), infer = TRUE, type = "response"))
agreement_probabilities <- as.data.frame(emmeans(agreement_model, ~ op * vote, type = "response"))
for (name in c("primary_contrasts", "primary_probabilities", "vote_probabilities", "vote_contrasts", "agreement_probabilities")) {
  write.csv(get(name), file.path(out, paste0(name, ".csv")), row.names = FALSE)
}
timings <- lapply(d$timings, fromJSON)
after_selection <- vapply(seq_len(nrow(d)), function(i) {
  e <- fromJSON(d$detail_events[i])
  d$opened[i] && !any(e$open & e$at <= timings[[i]]$finalAnswerAt)
}, logical(1))
primary_differences <- list(RSR = test(s$wide$d_rsr), RAIR = test(s$wide$d_rair), H2 = test(s$wide$D))
baseline_differences <- list(RSR = test(baseline$wide$d_rsr), RAIR = test(baseline$wide$d_rair), H2 = test(baseline$wide$D))
result <- list(
  versions = list(R = R.version.string, lme4 = as.character(packageVersion("lme4")),
                  emmeans = as.character(packageVersion("emmeans"))),
  counts = list(main = nrow(d), opened = sum(d$opened), eligible = nrow(eligible),
                participants_eligible = length(unique(eligible$session)), items_eligible = length(unique(eligible$item_id)),
                score_cells = sum(is.finite(s$long$value)), small_score_cells = sum(s$long$eligible %in% 1:2),
                after_answer_selection_main = sum(after_selection),
                after_answer_selection_eligible = sum(after_selection & d$agreement == 0)),
  primary = primary_differences, baseline = baseline_differences,
  assumptions = list(RSR = shapiro(s$wide$d_rsr), H2 = shapiro(s$wide$D),
                     wilcoxon_RSR = wilcox(s$wide$d_rsr), wilcoxon_H2 = wilcox(s$wide$D),
                     outliers_RSR = sum(abs(scale(s$wide$d_rsr)) > 3, na.rm = TRUE),
                     outliers_H2 = sum(abs(scale(s$wide$D)) > 3, na.rm = TRUE)),
  h2_matched = list(d_rsr = mean(cor_rows$d_rsr), d_rair = mean(cor_rows$d_rair),
                   scores = lapply(cor_rows[, c("RSR_subagents", "RSR_team", "RAIR_subagents", "RAIR_team")], mean)),
  directions = list(RSR = direction(s$wide$d_rsr), RAIR = direction(s$wide$d_rair)),
  correlation = list(n = nrow(cor_rows), r = unname(correlation$estimate), p = correlation$p.value),
  blocks = block_stats,
  order = list(groups = lapply(order_values, desc), t = unname(order_test$statistic),
               df = unname(order_test$parameter), p = order_test$p.value,
               balanced_mean = mean(vapply(order_values, mean, numeric(1)))),
  around_check = c(test(around_check$after - around_check$before, "two.sided"),
                   list(before = mean(around_check$before), after = mean(around_check$after))),
  first_last = eligible %>% mutate(bin = (position - 1) %/% 4) %>%
    filter(bin %in% c(0, 9)) %>% group_by(bin) %>% summarise(trials = n(), rate = mean(switch)),
  vote_counts = eligible %>% group_by(vote, measure) %>% summarise(n = n(), .groups = "drop"),
  agreement_counts = agreement_open %>% group_by(vote) %>% summarise(n = n(), switched = sum(switch), rate = mean(switch), .groups = "drop"),
  likelihood_ratios = list(switching = lr(switching, switching_interactions),
    vote_measure = lr(vote_no_measure, vote_model), vote_op = lr(vote_no_op, vote_model),
    vote_full = lr(vote_model, vote_full), agreement_op = lr(agreement_model, agreement_interactions),
    opening = lr(opening_model, opening_interactions), detail_block = lr(detail_block_reduced, detail_block),
    detail_op = lr(detail_base, detail_op)),
  power = list(H1 = power.t.test(n = primary_differences$RSR$n, delta = .30, sd = 1,
                                sig.level = .05, type = "paired", alternative = "one.sided")$power,
               H2 = power.t.test(n = primary_differences$H2$n, delta = .30, sd = 1,
                                sig.level = .05, type = "one.sample", alternative = "one.sided")$power),
  diagnostics = lapply(models, function(m) list(singular = isSingular(m),
                        convergence_messages = m@optinfo$conv$lme4$messages)))
write_json(result, file.path(out, "results.json"), pretty = TRUE, auto_unbox = TRUE, digits = 16, na = "null")
saveRDS(models, file.path(out, "models.rds"))
writeLines(capture.output(sessionInfo()), file.path(out, "session-info.txt"))

# Match the existing grayscale figures and retain vector PDF output.
palette <- c(subagents = "#9c9bb0", team = "#17162e")
theme_study <- theme_minimal(base_size = 12, base_family = "sans") +
  theme(text = element_text(colour = "#17162e"), panel.grid.minor = element_blank(),
        panel.grid.major.x = element_blank(), panel.grid.major.y = element_line(colour = "#e3e2ec"),
        axis.text = element_text(colour = "#77768d"), legend.position = "top",
        legend.title = element_blank(), plot.title = element_text(size = 12),
        strip.text = element_text(size = 12), plot.margin = margin(7, 10, 7, 7))
score_plot_data <- s$long %>% filter(is.finite(value)) %>%
  mutate(measure = factor(measure, c("RSR", "RAIR")), x = ifelse(measure == "RSR", 0, 2.6) + ifelse(condition == "team", 1, 0))
score_summaries <- summaries %>% mutate(x = ifelse(measure == "RSR", 0, 2.6) + ifelse(condition == "team", 1, 0))
p_scores <- ggplot(score_plot_data, aes(x, value, colour = condition)) +
  geom_point(position = position_jitter(width = .08, height = 0), alpha = .65, size = 1.8) +
  geom_errorbar(data = score_summaries, aes(x = x + .27, y = mean, ymin = low, ymax = high),
                inherit.aes = FALSE, width = .12, colour = "#17162e", linewidth = .8) +
  geom_point(data = score_summaries, aes(x = x + .27, y = mean), inherit.aes = FALSE,
             shape = 95, colour = "#17162e", size = 6) +
  scale_colour_manual(values = palette, guide = "none") +
  scale_x_continuous(breaks = c(0, 1, 2.6, 3.6), labels = c("Subagents\nn = 36", "Agent teams\nn = 44", "Subagents\nn = 39", "Agent teams\nn = 42")) +
  scale_y_continuous(limits = c(-.02, 1.02), breaks = seq(0, 1, .25)) +
  labs(title = "(a) Scores with opened details", x = "RSR                              RAIR", y = "Score per participant") + theme_study
diff_data <- s$wide %>% select(d_rsr, d_rair, D) %>% pivot_longer(everything(), names_to = "measure", values_to = "value") %>%
  filter(is.finite(value)) %>% mutate(measure = factor(measure, c("d_rsr", "d_rair", "D")))
diff_summary <- bind_rows(lapply(levels(diff_data$measure), function(m) data.frame(measure = m, as.data.frame(desc(diff_data$value[diff_data$measure == m])))))
p_diff <- ggplot(diff_data, aes(measure, value)) + geom_hline(yintercept = 0, colour = "#77768d", linewidth = .3) +
  geom_point(position = position_jitter(width = .08, height = 0), colour = "#9c9bb0", size = 1.8, alpha = .8) +
  geom_errorbar(data = diff_summary, aes(y = mean, ymin = low, ymax = high), width = .15, colour = "#17162e", linewidth = .8) +
  geom_point(data = diff_summary, aes(y = mean), shape = 95, colour = "#17162e", size = 6) +
  scale_x_discrete(labels = c("dRSR\nn = 34", "dRAIR\nn = 37", "D\nn = 31")) +
  labs(title = "(b) Paired differences", x = NULL, y = "Difference") + theme_study
pdf(file.path(figures, "Figure_Reliance_Scores.pdf"), width = 9.4, height = 5.3, useDingbats = FALSE)
grid.newpage(); pushViewport(viewport(layout = grid.layout(1, 2, widths = c(.6, .4))))
print(p_scores, vp = viewport(layout.pos.row = 1, layout.pos.col = 1))
print(p_diff, vp = viewport(layout.pos.row = 1, layout.pos.col = 2)); dev.off()
p_curve <- ggplot(curve, aes(x, rate, colour = condition, fill = condition,
                             group = interaction(condition, bin %/% 5))) +
  geom_ribbon(aes(ymin = low, ymax = high), alpha = .15, colour = NA) +
  geom_line(linewidth = .85) + geom_point(size = 2.8, shape = 21, stroke = .9, colour = "white") +
  geom_vline(xintercept = 20.5, linetype = "dotted", colour = "#77768d") +
  scale_colour_manual(values = palette, labels = c("Subagents", "Agent teams")) +
  scale_fill_manual(values = palette, labels = c("Subagents", "Agent teams")) +
  scale_y_continuous(limits = c(0, 1), breaks = seq(0, 1, .2), labels = function(x) paste0(100*x, "%")) +
  scale_x_continuous(breaks = c(1, 10, 20, 30, 40)) +
  labs(x = "Trial position, groups of four trials", y = "Switching to the advice") + theme_study
ggsave(file.path(figures, "Figure_Switching_Course.pdf"), p_curve, width = 9.4, height = 4.9, device = "pdf", useDingbats = FALSE)
vote_probabilities$panel <- ifelse(vote_probabilities$measure == "RAIR", "(a) RAIR trials", "(b) RSR trials")
agreement_probabilities$panel <- "(c) Agreement trials"
pred <- bind_rows(vote_probabilities, agreement_probabilities)
pred$panel <- factor(pred$panel, c("(a) RAIR trials", "(b) RSR trials", "(c) Agreement trials"))
p_vote <- ggplot(pred, aes(vote, prob, colour = op, group = op)) +
  geom_line(linewidth = .8, position = position_dodge(.10)) +
  geom_errorbar(aes(ymin = asymp.LCL, ymax = asymp.UCL), width = 0, linewidth = .8, position = position_dodge(.10)) +
  geom_point(size = 2.8, position = position_dodge(.10)) +
  facet_wrap(~panel, nrow = 1, scales = "free_y") + scale_colour_manual(values = palette, labels = c("Subagents", "Agent teams")) +
  scale_x_discrete(labels = c("All agree", "One\ndisagrees")) +
  geom_blank(data = data.frame(panel = rep(levels(pred$panel), each = 2),
                               vote = "all_agree", prob = c(0, 1, 0, 1, 0, .25)),
             aes(vote, prob), inherit.aes = FALSE) +
  scale_y_continuous(labels = function(x) paste0(100*x, "%")) +
  labs(x = NULL, y = "Estimated probability of switching") + theme_study
ggsave(file.path(figures, "Figure_Disagreeing_Agent.pdf"), p_vote, width = 9.4, height = 4.9, device = "pdf", useDingbats = FALSE)
cat("Finished filtered reliance analysis in", out, "\n")
