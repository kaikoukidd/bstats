eval_multivariate <- function(req) {
  Mp <- to_mat(req$multivariate$pca_x)
  Mp_new <- to_mat(req$multivariate$pca_x_new)
  pc <- prcomp(Mp, center = TRUE, scale. = TRUE)
  list(
    pca_sdev = as.numeric(pc$sdev),
    pca_rotation = as.numeric(t(pc$rotation)),
    pca_scores = as.numeric(t(pc$x)),
    pca_transformed = as.numeric(t(predict(pc, newdata = Mp_new)))
  )
}
