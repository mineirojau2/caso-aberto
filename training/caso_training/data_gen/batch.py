"""Run one batch of pairs: keep generating cases until the target number of pairs exists.

Used by the progress app (``caso_training.data_gen.progress_app``) and by its ``--no-gui``
mode. Pairs are handed to ``on_pair`` as they are finished, so the caller can write them to
disk and show them while the batch runs. Nothing is held in memory beyond the counts.

``wait`` is called before each pair. It returns False to stop the batch; the app uses it for
pause and stop. Seeds are consumed in order, so the next batch can start where this one ended.
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from caso_training.data_gen.pairs import Pair, iter_pairs
from caso_training.world.generator import generate
from caso_training.world.verifier import verify

BATCH_SIZE = 1000


@dataclass
class BatchResult:
    start_seed: int
    next_seed: int
    target: int
    done: int = 0
    accepted: int = 0
    discarded_attempts: int = 0
    stopped: bool = False
    skipped_seeds: list[int] = field(default_factory=list)
    rejection_reasons: Counter[str] = field(default_factory=Counter)

    def to_stats(self, teacher: str, marker: str) -> dict[str, Any]:
        return {
            "marker": marker,
            "teacher": teacher,
            "start_seed": self.start_seed,
            "next_seed": self.next_seed,
            "pairs_target": self.target,
            "pairs_total": self.done,
            "pairs_accepted": self.accepted,
            "pairs_failed_all_attempts": self.done - self.accepted,
            "discarded_attempts": self.discarded_attempts,
            "pass_rate": (self.accepted / self.done) if self.done else 0.0,
            "rejection_reasons": dict(sorted(self.rejection_reasons.items())),
            "seeds_skipped_by_verifier": self.skipped_seeds,
            "stopped_by_user": self.stopped,
        }


def generate_batch(
    teacher: Any,
    start_seed: int,
    target: int,
    rng: random.Random,
    on_pair: Callable[[Pair], None] | None = None,
    wait: Callable[[], bool] | None = None,
) -> BatchResult:
    result = BatchResult(start_seed=start_seed, next_seed=start_seed, target=target)
    seed = start_seed
    while result.done < target:
        if wait is not None and not wait():
            result.stopped = True
            break
        spec = generate(seed)
        if not verify(spec).ok:
            result.skipped_seeds.append(seed)
            seed += 1
            continue
        for pair in iter_pairs(spec, seed, teacher, rng):
            if wait is not None and not wait():
                result.stopped = True
                break
            result.done += 1
            result.accepted += int(pair.accepted)
            for attempt in pair.attempt_log:
                if not attempt["accepted"]:
                    result.discarded_attempts += 1
                    result.rejection_reasons.update(
                        issue.split(":", 1)[0] for issue in attempt["issues"]
                    )
            if on_pair is not None:
                on_pair(pair)
            if result.done >= target:
                break
        if result.stopped:
            break
        seed += 1
    result.next_seed = seed
    return result
