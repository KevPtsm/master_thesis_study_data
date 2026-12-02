#!/usr/bin/env Rscript
# Count distinct agents with at least one detail opening in every included main trial.

suppressPackageStartupMessages({
  library(ggplot2)
  library(jsonlite)
})
script_arg <- grep("^--file=", commandArgs(), value = TRUE)
data_dir <- dirname(dirname(normalizePath(sub("^--file=", "", script_arg))))
out_dir <- file.path(data_dir, "analysis", "agent-detail-openings")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

trials <- read.csv(file.path(data_dir, "raw", "main_trials.csv"),
                   stringsAsFactors = FALSE)
trials <- trials[tolower(as.character(trials$included_in_analysis)) == "true", ]
stopifnot(nrow(trials) == 2200, length(unique(trials$session)) == 55,
          !anyDuplicated(trials$record),
          all(table(trials$condition) == 1100))
trials$agents_opened <- vapply(trials$detail_events, function(value) {
  events <- fromJSON(value)
  agents <- unique(events$agent[events$open %in% TRUE])
  stopifnot(all(agents %in% 0:2))
  length(agents)
}, integer(1))
counts <- as.data.frame(table(
  condition = factor(trials$condition, c("subagents", "team")),
  agents_opened = factor(trials$agents_opened, 0:3)))
names(counts)[3] <- "trials"
counts$total_trials <- 1100L
counts$percent <- 100 * counts$trials / counts$total_trials
stopifnot(sum(counts$trials) == 2200,
          sum(counts$trials[counts$agents_opened != "0"]) == 837,
          identical(as.integer(counts$trials[counts$condition == "subagents"]),
                    c(705L, 120L, 43L, 232L)),
          identical(as.integer(counts$trials[counts$condition == "team"]),
                    c(658L, 155L, 54L, 233L)))
write.csv(counts, file.path(out_dir, "agent_detail_openings.csv"), row.names = FALSE)

plot_counts <- droplevels(counts[counts$agents_opened != "0", ])
plot <- ggplot(plot_counts, aes(agents_opened, trials, fill = condition)) +
  geom_col(position = position_dodge(width = .8), width = .7) +
  geom_text(aes(label = trials), position = position_dodge(width = .8),
            vjust = -.5, colour = "#17162e", size = 3.8) +
  scale_fill_manual(values = c(subagents = "#9c9bb0", team = "#17162e"),
                    labels = c("Subagents", "Agent teams"), name = NULL) +
  scale_x_discrete(labels = c("1 agent", "2 agents", "3 agents")) +
  scale_y_continuous(limits = c(0, 300), breaks = seq(0, 300, 50),
                     expand = expansion(mult = c(0, 0))) +
  labs(x = "Agent details opened per trial", y = "Trials") +
  theme_minimal(base_size = 12, base_family = "sans") +
  theme(text = element_text(colour = "#17162e"),
        panel.grid.minor = element_blank(),
        panel.grid.major.x = element_blank(),
        panel.grid.major.y = element_line(colour = "#e3e2ec", linewidth = .3),
        axis.text = element_text(colour = "#77768d"),
        axis.title.x = element_text(margin = margin(t = 9)),
        legend.position = "top", plot.margin = margin(6, 9, 6, 6))
figure <- file.path(out_dir, "Figure_Agent_Detail_Openings.pdf")
ggsave(figure, plot, width = 7.8, height = 3.7, units = "in", device = cairo_pdf)
if ("--sync-thesis" %in% commandArgs(trailingOnly = TRUE)) {
  target <- file.path(dirname(data_dir), "thesis", "figures", basename(figure))
  stopifnot(dir.exists(dirname(target)), file.copy(figure, target, overwrite = TRUE))
}
print(counts, row.names = FALSE)
cat("Figure:", figure, "\n")
