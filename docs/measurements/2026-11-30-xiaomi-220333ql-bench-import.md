# Bench import, three sessions of 2026-11-30 (SELF_REPORTED)

**Status:** three repetitions of `standard_session_v1` on one phone, measured by the app itself in bench mode and imported with `python -m caso_bench import`. Nothing was measured from outside the phone. Not reviewed. Not a result under ADR 0002.

**Build measured:** commit `8c2f76d7998db01cb8187fa6b3eae98008b01090` (debug build, `dev.imaginarium.sample` 0.1.0). This is the commit the files record. The bench's own checkout is at a later commit, so these numbers belong to `8c2f76d` and must not be mixed with measurements from other commits.

**Device:** Xiaomi 220333QL (self-reported), Android 13 (API 33), chip SM6225, 2.6 GB RAM.

**Scenario:** `standard_session_v1`, sha256 `a7fe355054f52f5ce4407db84a424ee6d0836a813ad36e9800140333b711f7c8`. The hash matches the bench file, so the app played the same script.

**Source files** (kept outside the repository, as in `bench/results/`): `17f434ef-27fa-41c8-bb8c-e1f71ac29d01`, `1bd80552-2882-45c0-ba6a-fd45e5eadfc7`, `5d6b0c78-34f5-4e6d-bd7f-8af194a852c4`. Imported in this order.

## Protocol

| Repetition | Started (UTC) | Battery at start | Duration | Completed | Deviations |
| --- | --- | --- | --- | --- | --- |
| 1 (`17f434ef`) | 2026-11-30 18:54:12 | 84 % | 1804.4 s | yes | none recorded |
| 2 (`1bd80552`) | 2026-11-30 18:23:27 | 86 % | 1803.7 s | yes | none recorded |
| 3 (`5d6b0c78`) | 2026-11-30 19:24:55 | 83 % | 1804.5 s | yes | none recorded |

The import printed no protocol warnings: each start battery was inside the 80 % to 90 % window of CLAUDE.md section 9. The files do not record the 10-minute rest before the series, the charger state beyond "not charging", or the room temperature. Those points are not verified.

The import order is the order of the file names above. The series folder is named with the import time, which is why it differs from the start times.

## Results

| Metric | Median | p90 | Stdev | Values (rep 1, 2, 3) |
| --- | --- | --- | --- | --- |
| Peak PSS (MB) | 51.6 | 55.4 | 3.8 | 48.8, 56.3, 51.6 |
| Maximum temperature (°C) | 34.0 | 34.8 | 0.8 | 34.0, 35.0, 33.5 |
| Battery drop (%) | 1.0 | 1.0 | 0.0 | 1, 1, 1 |
| Latency (ms) | not measured | not measured | n/a | none |

The median and p90 come from `caso_bench` (`summary.md`). The 1 % battery steps are too coarse to say anything about consumption. Each session has only 180 samples and 2 markers (`session_start` and `session_done`).

## Why there is no latency

No turn was answered in any of the three sessions (`turns_answered: 0`). The app wrote no turn markers, so there is no latency to report. The engine has no speech pipeline yet, and the latency hooks are still pending (`docs/STATUS.md`, Phase 1). These sessions therefore measure memory, temperature and battery only, and say nothing about the latency targets in CLAUDE.md section 2.4.

## Limits

- One phone, one build, one day. Repetitions show spread, not a result.
- Self-reported: the app measured itself. Memory is the app's PSS, not the whole engine (the engine's language model, speech recognition and synthesis are not in this build).
- Model versions are not recorded in these files. The app contract does not report them yet.
- Battery is in whole percent.

Raw data for each repetition (`samples.csv`, `markers.log`, `meta.json`) stays in `bench/results/`, which is not committed.
