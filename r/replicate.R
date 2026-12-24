# Independent replication of the headline estimates in base R (no packages).
# Run from the project folder:  Rscript r/replicate.R
features <- c("weekly_spend","weekly_trips","basket_value","active_share","private_share",
              "discount_share","coupon_per_week","departments","recency_weeks","spend_trend")
estimate <- function(path) {
  d <- read.csv(path)
  change <- d$post - d$pre
  X <- as.data.frame(scale(d[, features])); X$treated <- d$treated
  p <- fitted(glm(treated ~ ., data = X, family = binomial()))
  w <- ifelse(d$treated == 1, 1 - p, p)                       # overlap weights
  m <- d$treated == 1
  c(naive = mean(d$post[m]) - mean(d$post[!m]),
    did_unweighted = mean(change[m]) - mean(change[!m]),
    did_overlap = weighted.mean(change[m], w[m]) - weighted.mean(change[!m], w[!m]))
}
out <- NULL
for (cid in c("8","13","18")) for (kind in c("effect","placebo")) {
  e <- estimate(sprintf("outputs/frames/campaign_%s_%s.csv", cid, kind))
  out <- rbind(out, data.frame(campaign = cid, kind = kind, t(e)))
}
write.csv(out, "outputs/r_replication.csv", row.names = FALSE)
print(out, row.names = FALSE)
