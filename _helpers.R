# _helpers.R
# Shared base-R helpers for the static figures on the module pages.
# Sourced by a hidden setup chunk on each page. All data are made up.

col_blue   <- "#2f5d8a"
col_orange <- "#d9480f"
col_green  <- "#2f9e44"
col_grey   <- "#adb5bd"
col_ink    <- "#495057"

# Recessive axes and grid for every plot
base_plot <- function(xlim, ylim, xlab = "", ylab = "", main = "", grid_y = NULL) {
  plot(NA, xlim = xlim, ylim = ylim, xlab = xlab, ylab = ylab, main = main,
       axes = FALSE, xaxs = "i", yaxs = "i", font.main = 1, cex.main = 1.05,
       col.lab = col_ink)
  if (!is.null(grid_y)) abline(h = grid_y, col = "#e9ecef")
  axis(1, col = col_grey, col.axis = col_ink, cex.axis = 0.85)
  axis(2, col = col_grey, col.axis = col_ink, las = 1, cex.axis = 0.85)
}

# Kaplan–Meier by hand, base R only, so the same logic runs in the browser.
# status: 1 = event, 0 = censored. Returns one row per event time.
km_table <- function(time, status) {
  event_times <- sort(unique(time[status == 1]))
  at_risk <- sapply(event_times, function(t) sum(time >= t))
  events  <- sapply(event_times, function(t) sum(time == t & status == 1))
  data.frame(time = event_times, at_risk = at_risk, events = events,
             survival = cumprod(1 - events / at_risk))
}

# Draw a KM step curve from time 0, with optional censoring ticks
km_lines <- function(time, status, col = col_blue, lty = 1, lwd = 2.2, ticks = TRUE, end = NULL) {
  km <- km_table(time, status)
  last <- if (is.null(end)) max(time) else end
  lines(c(0, km$time, last), c(1, km$survival, tail(km$survival, 1)),
        type = "s", col = col, lty = lty, lwd = lwd)
  if (ticks) {
    cens <- time[status == 0]
    step_at <- function(t) { i <- sum(km$time <= t); if (i == 0) 1 else km$survival[i] }
    points(cens, sapply(cens, step_at), pch = 3, col = col, cex = 0.8)
  }
  invisible(km)
}

# Simulate exponential survival with uniform censoring and administrative end
sim_surv <- function(n, rate, censor_max, end) {
  event_time <- rexp(n, rate)
  censor_time <- pmin(runif(n, 0, censor_max), end)
  list(time = pmin(event_time, censor_time),
       status = as.numeric(event_time <= censor_time))
}

# Draw a labelled box with centred text (for hand-drawn diagrams)
box_node <- function(x, y, label, w = 1.6, h = 0.55, fill = "#ffffff",
                     border = col_ink, cex = 0.85, font = 1) {
  rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, col = fill, border = border, lwd = 1.5)
  text(x, y, label, cex = cex, font = font)
}
