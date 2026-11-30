"""Statistical regression detection between two evaluated versions."""

from __future__ import annotations

import statistics  # gives us mean() and variance()
from dataclasses import dataclass


class EvalResult:
    """Scores of one version of the agent."""

    def __init__(self, version_id, scores):
        self.version_id = version_id  # e.g. "v1" or "v2"
        self.scores = scores  # e.g. {"accuracy": [0.9, 0.8, 0.85]} -> 3 test cases


@dataclass
class RegressionReport:
    """Whether a candidate version regressed relative to a baseline, and why."""

    baseline_version_id: str
    candidate_version_id: str
    is_regression: bool
    metric_deltas: dict[str, float]
    likely_causes: list[str]


class RegressionDetector:
    """Compares EvalResults with a significance test and lists likely causes."""

    def __init__(self, significance_threshold: float = 0.05):
        # if p-value < threshold, the change is real; otherwise it is probably luck
        self.significance_threshold = significance_threshold

    def detect(self, baseline, candidate, config_diff) -> RegressionReport:
        """Determine whether the candidate regressed and rank likely causes."""
        metric_deltas = {}  # change of each metric
        is_regression = False  # assume no regression until proven otherwise
        for metric, old_scores in baseline.scores.items():
            if metric not in candidate.scores:  # can't compare a missing metric
                continue
            new_scores = candidate.scores[metric]
            # delta = new average - old average (we assume higher = better)
            delta = statistics.mean(new_scores) - statistics.mean(old_scores)
            metric_deltas[metric] = delta
            # a drop only counts if it is statistically significant
            if delta < 0 and self.get_p_value(old_scores, new_scores) < self.significance_threshold:
                is_regression = True
        # explain the regression only if there is one
        causes = self.find_causes(config_diff) if is_regression else []
        return RegressionReport(baseline.version_id, candidate.version_id,
                                is_regression, metric_deltas, causes)

    def get_p_value(self, old_scores, new_scores):
        # is the difference real or just luck?
        if len(old_scores) < 2 or len(new_scores) < 2:
            return 1.0  # too few scores to measure anything: "not sure"
        diff = statistics.mean(new_scores) - statistics.mean(old_scores)
        # noise = how much scores jump around by luck (more variance = more noise)
        noise = (statistics.variance(old_scores) / len(old_scores)
                 + statistics.variance(new_scores) / len(new_scores)) ** 0.5
        if noise == 0:  # avoid dividing by zero
            return 0.0 if diff != 0 else 1.0
        t = diff / noise  # the difference measured in "noise units"
        # big |t| -> small p-value -> the difference is probably real
        return 2 * statistics.NormalDist().cdf(-abs(t))

    def find_causes(self, config_diff):
        # rank the changed config fields, biggest change first
        # config_diff example: {"temperature": (0.2, 0.4)} -> (old, new)
        causes = []
        for name, (old_value, new_value) in config_diff.items():
            # numbers: relative change (0.2 -> 0.4 = 1.0); text: fixed score of 1
            if isinstance(old_value, (int, float)) and old_value != 0:
                score = abs(new_value - old_value) / abs(old_value)
            else:
                score = 1
            causes.append((score, f"{name}: {old_value} -> {new_value}"))
        causes.sort(reverse=True)  # biggest score first
        return [text for _, text in causes]  # keep only the texts


'''# small test: run the file to try it
if __name__ == "__main__":
    v1 = EvalResult("v1", {"accuracy": [0.9, 0.85, 0.92, 0.88, 0.9, 0.91]})
    v2 = EvalResult("v2", {"accuracy": [0.7, 0.65, 0.72, 0.68, 0.7, 0.71]})
    changes = {"temperature": (0.2, 0.4), "system_prompt": ("old", "new")}
    report = RegressionDetector().detect(v1, v2, changes)
    print("Regression:", report.is_regression, "| Deltas:", report.metric_deltas)
    print("Causes:", report.likely_causes)
    '''