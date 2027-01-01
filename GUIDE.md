# From one task to a comparison

## Inspect without running generated code

Run the commands below in a checkout of the public repository. The sample contains the train prompt, the fixed-scene globe and an aquarium edit. Each output path must be new.

```sh
python3 bench.py check
python3 bench.py inputs sample --sample
python3 bench.py inputs text --track F
python3 bench.py inputs all-inputs --all
python3 bench.py result F043
python3 download.py videos --task F043
python3 verify.py videos/F-01.zip
```

The input folders omit baseline submissions, model judgments and timings. The release is public. These tasks cannot serve as an unseen holdout. Keep the 100 additional design results separate. The two judges evaluated 400 pairs, including development and transfer examples.

## Run a new generation agent

1. Start with `python3 bench.py inputs example --task F043`. Give one fresh session the complete contents of v16.txt and another fresh session blender.txt. Both end in the identical user brief. Use the same model, budget and machine conditions. Neither session should see the other program or archived answers.
2. Save each first submission verbatim. Record model version, sampling settings, prompt digest, authoring seconds, usage and attempts that failed. To inspect the original programs use the member IDs printed by `bench.py result` and the hashes in programs.csv.
3. Review the code. Run only trusted programs in disposable offline environments. Follow [DEMO.md](DEMO.md) with the corresponding submission on standard input. Do not retry a failed first submission in the primary results. Record execution seconds and preserve the output digest.
4. With the numerical dependencies installed, run `python3 bench.py video F043 movie.mp4`. The command checks frame count, frame dimensions and frame rate. A decode pass establishes delivery only. Use [PROTOCOL.md](PROTOCOL.md) to construct the two assessment orders.
5. For full-track comparisons prepare numbers.csv under a new filename. Keep every attempt and run `python3 evaluate.py --track F --runs my.csv`. Report delivery counts alongside the joint-success timing ratio. State your own pricing assumptions. To reproduce the paper's prices, confidence intervals and judge gap run `python3 statistics_check.py`.

## Fixed scenes and edits

For S, compare the matched videos or analyze the 100 designs as clusters. The supplied settings and geometry digest cannot reconstruct a scene. Rebuilding from the English description is a different experiment. For E, see [the retrieval guide](FOOTAGE.md). Verify a silent experimental input before supplying a contact sheet. See [SOURCES.md](SOURCES.md). If the input differs, keep those results outside the original comparison.

The main benchmark measures a paired workflow. It does not rank an unrelated model against the original agent on a common quality scale. New results should identify the agent, tools, selected tasks, failed attempts, analysis sample, hardware and evaluation protocol.
