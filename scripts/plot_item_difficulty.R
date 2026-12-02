#!/usr/bin/env Rscript
# Descriptive item difficulty from all included main trials, before AI advice.
# Run with --sync-thesis to copy the vector figure into the thesis.

suppressPackageStartupMessages(library(ggplot2))
script_arg <- grep("^--file=", commandArgs(), value = TRUE)
data_dir <- dirname(dirname(normalizePath(sub("^--file=", "", script_arg))))
out_dir <- file.path(data_dir, "analysis", "item-difficulty")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

trials <- read.csv(file.path(data_dir, "raw", "main_trials.csv"),
                   stringsAsFactors = FALSE)
trials <- trials[tolower(as.character(trials$included_in_analysis)) == "true", ]
stopifnot(nrow(trials) == 2200, length(unique(trials$session)) == 55,
          length(unique(trials$item_id)) == 40,
          !anyDuplicated(paste(trials$session, trials$item_id)))

labels <- c(
  "nelson-colosseum" = "Nelson's Column / Colosseum",
  "camel-ostrich" = "Camel / Ostrich",
  "eiffel-berlintv" = "Eiffel Tower / Berlin TV Tower",
  "bigben-liberty" = "Big Ben / Statue of Liberty",
  "eiffel-angelfalls" = "Eiffel Tower / Angel Falls",
  "container-elephant" = "Shipping container / African elephant",
  "uluru-liberty" = "Uluru / Statue of Liberty",
  "washington-spaceneedle" = "Washington Monument / Space Needle",
  "pisa-sphinx" = "Leaning Tower of Pisa / Great Sphinx",
  "hooverdam-goldengate" = "Hoover Dam / Golden Gate Bridge towers",
  "penguin-greatdane" = "Emperor penguin / Great Dane",
  "taipei-petronas" = "Taipei 101 / Petronas Towers",
  "eiffel-goldengate" = "Eiffel Tower / Golden Gate Bridge towers",
  "redwood-sequoia" = "Coast redwood / General Sherman tree",
  "empirestate-tokyotower" = "Empire State Building / Tokyo Tower",
  "sequoia-bigben" = "General Sherman tree / Big Ben",
  "pisa-bigben" = "Leaning Tower of Pisa / Big Ben",
  "pyramid-redwood" = "Great Pyramid of Giza / Coast redwood",
  "tajmahal-notredame" = "Taj Mahal / Notre-Dame towers",
  "blackpool-washington" = "Blackpool Tower / Washington Monument",
  "rushmore-moai" = "Mount Rushmore face / Moai statue",
  "tokyotower-chrysler" = "Tokyo Tower / Chrysler Building",
  "cologne-liberty" = "Statue of Liberty / Cologne Cathedral",
  "saturnv-bigben" = "Saturn V rocket / Big Ben",
  "sydney-notredame" = "Sydney Opera House / Notre-Dame towers",
  "pyramid-liberty" = "Great Pyramid of Giza / Statue of Liberty",
  "a380-brandenburg" = "Airbus A380 / Brandenburg Gate",
  "arc-towerbridge" = "Arc de Triomphe / Tower Bridge",
  "goal-basketball" = "Football goal / Basketball hoop",
  "hollywood-bus" = "Hollywood Sign letter / Double-decker bus",
  "cologne-redwood" = "Cologne Cathedral / Coast redwood",
  "brandenburg-christ" = "Brandenburg Gate / Christ the Redeemer",
  "human-chimp" = "Adult man / Chimpanzee",
  "pyramid-jet" = "Boeing 747 / Great Pyramid of Giza",
  "uluru-jet" = "Boeing 747 / Uluru",
  "elephant-camel" = "African elephant / Camel",
  "cntower-burj" = "CN Tower / Burj Khalifa",
  "ostrich-dog" = "German Shepherd / Ostrich",
  "tennis-volleyball" = "Tennis net / Volleyball net",
  "bus-basketball" = "Double-decker bus / Basketball hoop"
)

items <- do.call(rbind, lapply(split(trials, trials$item_id), function(rows) {
  stopifnot(nrow(rows) == 55, length(unique(rows$ground_truth)) == 1,
            length(unique(rows$object_a)) == 1, length(unique(rows$object_b)) == 1)
  data.frame(item_id = rows$item_id[1], object_a = rows$object_a[1],
             object_b = rows$object_b[1], n = nrow(rows),
             correct_initial = sum(rows$initial_answer == rows$ground_truth))
}))
items$correct_percent <- 100 * items$correct_initial / items$n
items <- items[order(items$correct_percent, items$item_id), ]
stopifnot(setequal(items$item_id, names(labels)),
          sum(items$correct_initial) == 1492)
items$label <- unname(labels[items$item_id])
write.csv(items, file.path(out_dir, "item_difficulty.csv"), row.names = FALSE)
items$label <- factor(items$label, levels = rev(items$label))

plot <- ggplot(items, aes(correct_percent, label)) +
  geom_col(fill = "#9c9bb0", width = .65) +
  geom_text(aes(label = sprintf("%.0f%%", correct_percent)),
            hjust = -.18, size = 3.1, colour = "#17162e") +
  scale_x_continuous(breaks = seq(0, 100, 25),
                     labels = function(x) paste0(x, "%"), limits = c(0, 110),
                     expand = expansion(mult = c(0, 0))) +
  scale_y_discrete(expand = expansion(add = .6)) +
  labs(x = "Correct initial answers", y = NULL) +
  theme_minimal(base_size = 11, base_family = "sans") +
  theme(text = element_text(colour = "#17162e"),
        panel.grid.minor = element_blank(),
        panel.grid.major.y = element_blank(),
        panel.grid.major.x = element_line(colour = "#e3e2ec", linewidth = .3),
        axis.text.y = element_text(size = 10, colour = "#17162e"),
        axis.text.x = element_text(colour = "#77768d"),
        axis.title.x = element_text(margin = margin(t = 8)),
        plot.margin = margin(6, 8, 6, 4))

figure <- file.path(out_dir, "Figure_Item_Difficulty.pdf")
ggsave(figure, plot, width = 8, height = 9.8, units = "in", device = cairo_pdf)
if ("--sync-thesis" %in% commandArgs(trailingOnly = TRUE)) {
  target <- file.path(dirname(data_dir), "thesis", "figures", basename(figure))
  stopifnot(dir.exists(dirname(target)), file.copy(figure, target, overwrite = TRUE))
}
cat("Items:", nrow(items), "| Trials:", sum(items$n),
    "| Initial accuracy:", round(100 * sum(items$correct_initial) / sum(items$n), 2),
    "% | Median:", round(median(items$correct_percent), 2), "%\n")
cat("Figure:", figure, "\n")
