# Running archived submissions

## Render the archived F005 example

Use an isolated Linux x86-64 environment with Python 3.11, GNU Make, a C++17 compiler with OpenMP, and FFmpeg with libx264 on PATH. Create a virtual environment, install the pinned numerical dependencies, then run the checked-in example as a normal user. Keep network access off during execution. The hosts execute Python submissions directly and are not sandboxes. Use reviewed sources only.

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
make demo
~~~

The command compiles the Studio tracer and optics module, executes the original suction-head program, and checks all 120 frames in preview/movie.mp4 at 1024 × 1024 and 24 fps. It refuses to overwrite an existing preview. Use V13_LANES=3 make demo on smaller machines. The experiment used 12 lanes with five OpenMP threads each. The v13 names refer to the underlying native kernel reused by Studio 16.

For the Cycles example, use a second isolated Python 3.11 environment with the same numerical dependencies and bpy 4.5.3. Install FFmpeg and allow space for 120 temporary PNGs. Run from the repository root.

~~~sh
mkdir cycles-preview && cd cycles-preview
OMP_NUM_THREADS=64 OPENBLAS_NUM_THREADS=1 python3 -B ../examples/cycles.py < ../examples/F005-blender.py
python3 -B ../verify_demo.py movie.mp4
~~~

Both example submissions are the recorded program bytes. The demo uses relative library paths. The Cycles runner retains the F005 entry path and omits other backends. Refer to the measured ledger for timings. Replaying a program is different from asking a model to write it again. Machine, compiler and codec versions can change output bytes.

## Program archive

The two F005 files are also in programs.zip as F005-v16.py and F005-blender.py. Inspect the program before execution. Use a disposable isolated environment with no credentials, no network, unprivileged execution and resource limits. Never run an entire collection of untrusted submissions on a workstation.

For an E program the runner expects a silent 120-frame input.mp4 in a fresh working directory. Supply a lawfully obtained matching clip. From that directory run `python3 ../examples/edit.py pixel < E001-pixel.py` with the extracted submission, or use `blender` and its matching program in the bpy environment. The address and hash in sources.csv help identify the footage. A file retrieved today may differ from the cached clip. The original clip and overview sheet are excluded.
