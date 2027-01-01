# Evaluation protocol

## Compare recorded attempts

Run `python3 evaluate.py` for timing, delivery, cost and model choices. Run `python3 statistics_check.py` for the frozen study's 10,000 paired bootstrap draws, clustered replay analysis, token prices and stratified model comparisons. These scripts do not call a model. The reference scores describe particular judges and archived outputs.

For a new paired timing experiment use `python3 evaluate.py --track F --runs my.csv` with the same headers, IDs and route labels as numbers.csv. Record the new system names, machine, model settings, time limits and pricing alongside your run. Use one independent session per attempt, the same brief on each side and a single submission. Count failures, including syntax errors. For F and E record authoring and execution separately, their sum and the projected cost. For S provide execution times. Provide every task twice for the selected track. The script validates input structure and scores reported measurements. It does not verify what system produced a file. Changing inputs, hardware or scene assets changes the comparison.

## Compare two videos

Use the numerical dependencies in requirements.txt. For example, after extracting the train pair, run

```sh
python3 frames.py prepare F043 F043-v16.mp4 F043-blender.mp4 review
python3 frames.py score first.json second.json
```

For editing, add `--source input.mp4` using your own cleared input. The first command builds review/1 and review/2 with the same prompt. Show each order separately to a fresh judge without file paths or method labels. Attach the optional source sheet first, then A and B. Each sheet samples zero-based frames 3, 9, …, 117, fits each frame into a 288-pixel square and places four frames per row in five rows. The second presentation swaps A and B. Save each response in its own JSON file, for example `{"use":"A","realism":"T","adherence":"B"}`. Use U when unassessable. The second command maps both responses to workflow labels, averages their points and returns null on an unassessable order for that criterion.

Each pair contributes once. A split decision and two ties both give half credit. Keep the original decisions to tell them apart. For two fully assessed judges use the normalized fields of cross22.csv with `python3 evaluate.py --judgments new.csv`. Never replace U with T. Report exclusions per criterion. Neither a tie nor a playable video proves quality equivalence. These are model judgments. No human preferences were collected for this benchmark.
