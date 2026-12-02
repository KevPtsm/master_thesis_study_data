#!/usr/bin/env Rscript
# Reproduce the main-analysis trial selection from the de-identified records.
# Run with --sync-thesis to copy the vector figure into the thesis.

suppressPackageStartupMessages(library(ggplot2))
script_arg <- grep("^--file=", commandArgs(), value = TRUE)
data_dir <- dirname(dirname(normalizePath(sub("^--file=", "", script_arg))))
out_dir <- file.path(data_dir, "analysis", "trial-selection")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

trials <- read.csv(file.path(data_dir, "raw", "main_trials.csv"),
                   stringsAsFactors = FALSE)
trials <- trials[tolower(as.character(trials$included_in_analysis)) == "true", ]
stopifnot(nrow(trials) == 2200, length(unique(trials$session)) == 55,
          all(table(trials$session) == 40), !anyDuplicated(trials$record))
agreement <- trials$initial_answer == trials$recommendation
eligible <- trials[!agreement, ]
rsr <- eligible$initial_answer == eligible$ground_truth
rair <- eligible$recommendation == eligible$ground_truth
stopifnot(all(xor(rsr, rair)), sum(agreement) == 1236,
          nrow(eligible) == 964, sum(rsr) == 458, sum(rair) == 506)
opened <- vapply(eligible$detail_events, function(events) {
  any(jsonlite::fromJSON(events)$open %in% TRUE)
}, logical(1))
opened_rsr <- sum(rsr[opened])
opened_rair <- sum(rair[opened])
stopifnot(sum(opened) == 489, opened_rsr == 248, opened_rair == 241,
          length(unique(eligible$session[opened])) == 49)
counts <- data.frame(
  stage = c("main_trials", "agreement_excluded", "disagreement_included",
            "RSR", "RAIR", "opened_eligible", "opened_RSR", "opened_RAIR"),
  trials = c(nrow(trials), sum(agreement), nrow(eligible), sum(rsr), sum(rair),
             sum(opened), opened_rsr, opened_rair))
write.csv(counts, file.path(out_dir, "trial_counts.csv"), row.names = FALSE)

make_plot <- function(include_opened = FALSE) {
  ink <- "#17162e"
  segments <- data.frame(
    row = c(2, 2, 1, 1),
    start = c(0, nrow(eligible), 0, sum(rsr)),
    end = c(nrow(eligible), nrow(trials), sum(rsr), nrow(eligible)),
    fill = c("#17162e", "#e3e2ec", "#9c9bb0", "#17162e"),
    text_colour = c("#ffffff", ink, ink, "#ffffff"),
    label = c(
      sprintf("Disagreement\n%d (%.1f%%)",
              nrow(eligible), 100 * mean(!agreement)),
      sprintf("Agreement (excluded)\n%s (%.1f%%)",
              format(sum(agreement), big.mark = ","), 100 * mean(agreement)),
      paste0("RSR\n", sum(rsr)), paste0("RAIR\n", sum(rair))))
  totals <- data.frame(row = c(2, 1), n = c(nrow(trials), nrow(eligible)))
  row_labels <- c("Eligible trials", "All main trials")
  if (include_opened) {
    segments$row <- segments$row + 1
    totals$row <- totals$row + 1
    segments <- rbind(segments, data.frame(
      row = c(1, 1), start = c(0, opened_rsr),
      end = c(opened_rsr, sum(opened)),
      fill = c("#9c9bb0", "#17162e"), text_colour = c(ink, "#ffffff"),
      label = c(paste0("RSR\n", opened_rsr), paste0("RAIR\n", opened_rair))))
    totals <- rbind(totals, data.frame(row = 1, n = sum(opened)))
    row_labels <- c("Eligible trials\nwith opened details", row_labels)
  }
  plot <- ggplot() +
    geom_rect(data = segments,
              aes(xmin = start, xmax = end, ymin = row - .29, ymax = row + .29,
                  fill = fill)) +
    geom_text(data = segments,
              aes(x = (start + end) / 2, y = row, label = label,
                  colour = text_colour), size = 3.7, lineheight = 1.15) +
    geom_text(data = totals,
              aes(x = n + 45, y = row, label = format(n, big.mark = ",")),
              hjust = 0, size = 4, fontface = "bold", colour = ink) +
    scale_fill_identity() + scale_colour_identity() +
    scale_x_continuous(limits = c(0, 2450), breaks = seq(0, 2000, 500),
                       labels = function(x) format(x, big.mark = ",", trim = TRUE),
                       expand = expansion(mult = c(0, 0))) +
    scale_y_continuous(limits = c(.45, length(row_labels) + .55),
                       breaks = seq_along(row_labels), labels = row_labels,
                       expand = expansion(mult = c(0, 0))) +
    labs(x = "Number of trials", y = NULL) +
    theme_minimal(base_size = 12, base_family = "sans") +
    theme(text = element_text(colour = ink),
          panel.grid.minor = element_blank(),
          panel.grid.major.y = element_blank(),
          panel.grid.major.x = element_line(colour = "#e3e2ec", linewidth = .3),
          axis.text.y = element_text(colour = ink, margin = margin(r = 9)),
          axis.text.x = element_text(colour = "#77768d"),
          axis.title.x = element_text(margin = margin(t = 8)),
          plot.margin = margin(4, 8, 4, 4))
  plot
}

figures <- file.path(out_dir, c("Figure_Trial_Selection.pdf",
                               "Figure_Trial_Selection_Opened.pdf"))
ggsave(figures[1], make_plot(), width = 7.8, height = 3.2, units = "in",
        device = cairo_pdf)
ggsave(figures[2], make_plot(TRUE), width = 7.8, height = 4.4, units = "in",
        device = cairo_pdf)

if ("--sync-thesis" %in% commandArgs(trailingOnly = TRUE)) {
  targets <- file.path(dirname(data_dir), "thesis", "figures", basename(figures))
  stopifnot(dir.exists(dirname(targets[1])),
            all(file.copy(figures, targets, overwrite = TRUE)))
}
print(counts, row.names = FALSE)
cat("Figures:", paste(figures, collapse = "\n"), "\n")
