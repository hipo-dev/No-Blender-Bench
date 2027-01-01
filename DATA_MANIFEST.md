# Data dictionary

Version **v1.0.0** contains three UTF-8 CSV files in the repository root. The [project page](https://no-blender-bench.code-vision-model.com/#data) serves the same files. Counts exclude header rows. The measurements and model judgments are frozen. There are no human ratings. Verify the files with `shasum -a 256 -c SHA256SUMS` or `sha256sum -c SHA256SUMS`.

## numbers.csv

The key is `(task, route)`. Each of 3,000 task IDs occurs twice. Treat IDs as strings, preserving leading zeroes and suffixes.

| Task prefix | Code route | Blender route | Time field for the main result |
|---|---|---|---|
| F · generation | `v16` (CodeRender Trace v16) | `blender` (Cycles) | `serial_s` where both delivered |
| S · fixed scene | `S22` (CodeRender Raster v22) | `Cycles` | `execution_s` on all 1,000 conditions |
| E · editing | `pixel` (direct array operations) | `blender` (compositor) | `serial_s` on all 1,000 conditions |

- `delivered` equals 1 for a playable file and 0 for a failed delivery.
- `author_s`, `execution_s` and `serial_s` are seconds spent writing, running and doing both in sequence. Scene timing excludes shared export and final encoding. Empty values are inapplicable.
- `tokens` records the token total. `projected_usd` is a modeled cost per attempt. The generation estimate uses $2.856 per CPU worker-hour and $8, $0.40 and $40 per million fresh input, cached input and output tokens. The total token count alone cannot reconstruct the price breakdown.
- For the time ratio, divide summed Blender seconds by summed Code seconds over the same rows. For projected cost per playable file, include all attempts in the numerator and count only deliveries in the denominator.

## replay22.csv

One row per `task`. The 1,000 `main` rows match the S tasks in numbers.csv. The 100 `transfer` rows cover additional designs. Use `design` to group repeated settings and `group` for the design family. The paired time columns are `s22_seconds` and `cycles_seconds`.

The fields `use_orders`, `realism_orders` and `adherence_orders` record Astra choices on 50 development examples and the 100 additional designs. Empty cells mark unjudged cases. They are not ties.

## cross22.csv

The key is `(task, axis)`. The `set` field distinguishes 150 generation pairs (F), 100 edits (E), 50 development renders (development) and 100 additional designs (transfer). The `stratum` identifies the sampling group. Each pair has three axes covering intended use, visual realism and adherence to the brief.

Each `astra` and `gemini` cell gives two decisions. Code appeared first in the first presentation and second in the other. The letters already identify the chosen workflow.

| Letter | Meaning | Code score |
|---|---|---:|
| X | Code | 1 |
| T | Tie | 0.5 |
| B | Blender | 0 |

Average the two scores within a pair before averaging over pairs for the chosen axis. For example, XB and TT both score 0.5, but only XB flips. Agreement compares the judges' letters for the same presentation, counting identical ties. Both judges saw 20 sampled frames per output in each order. These comparisons cannot measure human preference or resolve every temporal artifact.
