"""Statistical regression detection between two evaluated versions."""

from __future__ import annotations

from dataclasses import dataclass, fields

from evaluator import EvalResult


@dataclass
class RegressionReport:
    """Whether a candidate version regressed relative to a baseline, and why."""

    # it just holds the final answer and  the statistics  that explain it
    baseline_version_id: str
    candidate_version_id: str
    is_regression: bool          # a test to see if the first version is worse than the second one 
    metric_deltas: dict[str, float]   # how much each metric changed
    likely_causes: list[str]     # what config changes might explain it


class Tester:
    """Tests a prompt version and stores its metrics."""

    def __init__(self):
        # keeps all tested versions in one place, keyed by their id (like "v1", "v2")
        self.results: dict[str, EvalResult] = {}

    def test_version(self, version_id: str, config: dict, metrics: dict[str, float]) -> EvalResult:
        '''it's a method that registers a version and its metrics and saves it for a comparistion later with other versions '''
        # build the result object from the metrics we measured (accuracy, latency, etc.)
        result = EvalResult(version_id=version_id, **metrics)
        # save it so we can compare with it later
        self.results[version_id] = result
        return result


class RegressionDetector:
    """Compares candidate metrics to baseline and flags drops bigger than the threshold."""

    def __init__(self, significance_threshold: float = 0.05):
        # see if the regression is significant enough to be considered as a real regression 
        # 0.05 = a 5% drop or more is considereda regression 
        self.significance_threshold = significance_threshold

    def detect(self, baseline: EvalResult, candidate: EvalResult, config_diff: dict) -> RegressionReport:

        metric_deltas = {}      # will store: metric name -> how much it changed
        regressed_metrics = []  # will store: names of metrics that got worse

        # --- accuracy ---
        # compare the new version's accuracy to the old one's
        delta = candidate.accuracy - baseline.accuracy
        metric_deltas["accuracy"] = delta
        # check if accuracy dropped by more than our threshold (relative to baseline)
        if baseline.accuracy != 0 and (delta / baseline.accuracy) < -self.significance_threshold:
            regressed_metrics.append("accuracy")

        # --- latency_ms ---
        # same idea, but for response time
        # this treats any drop the same way as accuracy, but a latency
        # drop (faster) is actually GOOD, not bad — this logic doesn't know that
        delta = candidate.latency_ms - baseline.latency_ms
        metric_deltas["latency_ms"] = delta
        if baseline.latency_ms != 0 and (delta / baseline.latency_ms) < -self.significance_threshold:
            regressed_metrics.append("latency_ms")

        # if ANY metric regressed, we call the whole thing a regression
        is_regression = len(regressed_metrics) > 0

        # if something regressed, try to explain why by listing what config changed
        # (e.g. "temperature: 0.2 -> 0.4") — this is just a guess at the cause,
        # not a guarantee
        #this part i didn't know how to treat it so i asked claude to generate it for me :
        likely_causes = (
            [f"{field}: {old} -> {new}" for field, (old, new) in config_diff.items()]
            if is_regression else []
        )

        # package everything into the final report
        return RegressionReport(
            baseline_version_id=baseline.version_id,
            candidate_version_id=candidate.version_id,
            is_regression=is_regression,
            metric_deltas=metric_deltas,
            likely_causes=likely_causes,
        )


if __name__ == "__main__":
    tester = Tester()

    # simulate testing two versions: v1 (baseline) and v2 (the new one we're checking)
    baseline = tester.test_version("v1", {"temperature": 0.2}, {"accuracy": 0.85, "latency_ms": 1200.0})
    candidate = tester.test_version("v2", {"temperature": 0.4}, {"accuracy": 0.70, "latency_ms": 1100.0})

    # what changed between the two configs (just for reporting purposes)
    config_diff = {"temperature": (0.2, 0.4)}

    detector = RegressionDetector(significance_threshold=0.05)
    report = detector.detect(baseline, candidate, config_diff)

    # print out the final result 
    print(f"Regression detected: {report.is_regression}")
    print(f"Metric deltas: {report.metric_deltas}")
    print(f"Likely causes: {report.likely_causes}")
