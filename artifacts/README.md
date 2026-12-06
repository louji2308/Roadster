# artifacts

Trained model outputs that the pipeline may load. Nothing here is required to run.

- `calibrator.json`: optional logistic calibrator (`roadster.ml.calibrate.Calibrator`).
  Absent file means the identity calibrator, so raw confidences pass through unchanged.

No sample-derived data may be written here (Strict Mode S).
