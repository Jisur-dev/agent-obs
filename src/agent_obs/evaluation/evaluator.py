"""Links prompt/agent configuration versions to evaluation outcomes."""

from __future__ import annotations

from dataclasses import dataclass
from unittest import result
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from regression import RegressionReport

 


@dataclass
class EvalResult:
    """The outcome of running one evaluation set against one configuration version."""

    version_id: str
    accuracy: float | None = None
    latency_ms: float | None = None
    cost_usd: float | None = None
    success_rate: float | None = None
    hallucination_rate: float | None = None
    user_rating: float | None = None

    

@dataclass
class Evaluator:
    """Runs an evaluation set against a version and records the outcome linkage."""

    def __init__(self, eval_set, storage=None):
        pass

    def evaluate(self, version_id: str, configuration) -> EvalResult:
            
            """PART 1. It tests one version and gives back an EvalResult."""

            successful_cases = []

            # An empty list. Every test case that the agent handles well will go in it.
            for test_case in self.test_cases:
             # A loop. We take the test cases one by one.
            # Each time, "test_case" is one dictionary like {"question": ..., "expected_output": ...}.
                response = self.agent(configuration, test_case["question"])
            # We call the agent with the prompt and the question.
            # test_case["question"] reads the question from the dictionary.
            # What the AI answers is saved in "response".
            
                if response == test_case["expected_output"]:
                 
                # "==" checks if two things are equal.
                # Is the response equal to the expected output?
            
                    successful_cases.append(test_case)
                    # Yes: we add this test case to the list.
            
            accuracy = len(successful_cases) * 100 / len(self.test_cases)
            # len() counts the items of a list.
            # successful cases * 100 / all test cases = percentage.
            # Example: 1 * 100 / 2 = 50.0
            result = EvalResult(version_id=version_id, accuracy=accuracy)
            # We build an EvalResult object. We fill the name and the accuracy.
            # The other fields stay None.
            
            self.storage[version_id] = result
             # We save the result under the version name, so we can find it later.
            
            return result
            # We give the result back to whoever called this method.      

    def evaluate_shadow(
        self, candidate_version_id: str, baseline_version_id: str
    ) -> RegressionReport:
        """Run a candidate version in shadow mode against the current baseline."""
        pass


"""Statistical regression detection between two evaluated versions."""


class EvalResult:
    """Scores of one version of the agent."""

    def __init__(self, version_id, scores):
        # the name of the version, for example "v1" or "v2"
        self.version_id = version_id
        # the scores of this version, one list of numbers per metric
        # example: {"accuracy": [0.9, 0.8, 0.85]} -> 3 test cases, 3 scores
        self.scores = scores


@dataclass
class RegressionReport:
    """Whether a candidate version regressed relative to a baseline, and why."""

    baseline_version_id: str
    candidate_version_id: str
    is_regression: bool
    metric_deltas: dict[str, float]
    likely_causes: list[str]


class RegressionDetector:
    """Compares EvalResults with statistical significance testing, and
    correlates regressions back to the specific configuration fields that
    changed (e.g. "temperature 0.2 -> 0.4" as a likely cause).
    """

    def __init__(self, significance_threshold: float = 0.05):
        # this is the limit for the p-value. If the p-value is smaller than 0.05,
        # we say the change is real. If it is bigger, it is probably just luck
        self.significance_threshold = significance_threshold

    def detect(self, baseline, candidate, config_diff) -> RegressionReport:
        """Determine whether the candidate regressed and rank likely causes."""
        # empty dictionary, we will fill it with the change of each metric
        metric_deltas = {}
        # we start by saying "no regression" and we change it later if we find one
        is_regression = False
        # now we go through each metric one by one (accuracy, ...)
        for metric in baseline.scores:
            # if the new version doesn't have this metric, we can't compare it
            # so we skip it and go to the next one
            if metric not in candidate.scores:
                continue
            # get the list of scores of both versions for this metric
            old_scores = baseline.scores[metric]
            new_scores = candidate.scores[metric]
            # delta = average of the new version - average of the old version
            # example: new = 0.70 and old = 0.90 -> delta = -0.20
            delta = statistics.mean(new_scores) - statistics.mean(old_scores)
            # save the delta so it shows up in the report
            metric_deltas[metric] = delta
            # if delta is negative, the score went down (I assume higher = better)
            if delta < 0:
                # the score went down, but maybe it's just luck
                # so we ask get_p_value() how sure we can be
                p_value = self.get_p_value(old_scores, new_scores)
                # small p-value = the drop is real, so we have a regression
                if p_value < self.significance_threshold:
                    is_regression = True
        # we only look for the causes if we really found a regression
        if is_regression:
            likely_causes = self.find_causes(config_diff)
        else:
            # no regression, so there is nothing to explain
            likely_causes = []
        # put everything in a report and give it back
        return RegressionReport(
            baseline_version_id=baseline.version_id,
            candidate_version_id=candidate.version_id,
            is_regression=is_regression,
            metric_deltas=metric_deltas,
            likely_causes=likely_causes,

def human_agent(configuration, question):
    print(f"\n[version: {configuration}]")
    answer = input(f"Q: {question}\nYour answer: ")
    return answer


test_cases = [
    {"question": "2+2?", "expected_output": "4"},
    {"question": "capital of France?", "expected_output": "Paris"},
]


def main():
    evaluator = Evaluator(test_cases=test_cases, agent=human_agent)

    version_id = input("Enter a version name to test (e.g. v1): ")
    evaluator.add_version(version_id, version_id)

    result = evaluator.evaluate(version_id, version_id)

    print("\nResult:", result)


if __name__ == "__main__":
    main()        
