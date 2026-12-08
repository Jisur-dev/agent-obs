"""Statistical regression detection between two evaluated versions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RegressionReport:
    """Whether a candidate version regressed relative to a baseline, and why."""

    baseline_version_id: str
    candidate_version_id: str
    is_regression: bool
    metric_deltas: dict[str, float]
    likely_causes: list[str]

class Tester:
    """Tests a prompt version and stores its metrics."""

    def __init__(self):
        self.results: dict[str, EvalResult] = {}  # keeps every tested version, keyed by version_id

    def test_version(self, version_id: str, config: dict, metrics: dict[str, float]) -> EvalResult:
        result = EvalResult(version_id, config, metrics)  # package this version's details into one object
        self.results[version_id] = result                 # save it so it can be reused as a baseline later
        return result
class RegressionDetector:
    """Compares candidate metrics to baseline and flags drops bigger than the threshold."""

    def __init__(self, significance_threshold: float = 0.05):
        self.significance_threshold = significance_threshold  # e.g. 0.05 = a 5% drop counts as regression

    def detect(self, baseline: EvalResult, candidate: EvalResult, config_diff: dict) -> RegressionReport:
        metric_deltas = {}       # will hold candidate - baseline for each metric
        regressed_metrics = []   # will hold the names of metrics that dropped too much

        for metric, base_value in baseline.metrics.items():   # go through every metric measured on the baseline
            cand_value = candidate.metrics.get(metric)        # get the same metric's value on the candidate
            if cand_value is None:                            # skip metrics the candidate doesn't have
                continue

            delta = cand_value - base_value   # positive = improved, negative = got worse
            metric_deltas[metric] = delta      # record the change for this metric

            if base_value != 0 and (delta / base_value) < -self.significance_threshold:
                # relative drop (delta / base_value) exceeds the allowed threshold -> flag it
                regressed_metrics.append(metric)

        is_regression = len(regressed_metrics) > 0  # True as soon as one metric regressed

        likely_causes = (
            [f"{field}: {old} -> {new}" for field, (old, new) in config_diff.items()]
            if is_regression else []
        )  # only explain the regression if one actually happened

        return RegressionReport(
            baseline_version_id=baseline.version_id,
            candidate_version_id=candidate.version_id,
            is_regression=is_regression,
            metric_deltas=metric_deltas,
            likely_causes=likely_causes,
        )
if __name__ == "__main__":
    tester = Tester()  # create one tester to run both versions through

    # test v1 first: this becomes the baseline everything else is measured against
    baseline = tester.test_version("v1", {"temperature": 0.2}, {"accuracy": 0.85, "latency": 1.2})

    # test v2 next: its metrics will be compared back to v1's
    candidate = tester.test_version("v2", {"temperature": 0.4}, {"accuracy": 0.70, "latency": 1.1})

    config_diff = {"temperature": (0.2, 0.4)}  # what actually changed between the two versions' configs

    detector = RegressionDetector(significance_threshold=0.05)  # flag drops bigger than 5%
    report = detector.detect(baseline, candidate, config_diff)  # run the comparison

    print(f"Regression detected: {report.is_regression}")
    print(f"Metric deltas: {report.metric_deltas}")
    print(f"Likely causes: {report.likely_causes}")    
