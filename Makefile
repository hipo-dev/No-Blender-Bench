CXX ?= g++
FLAGS = -std=c++17 -O3 -fopenmp -march=native -ffast-math -ffp-contract=fast -DBAKED_MOTION
.PHONY: audit build demo
audit:
	python3 -B evaluate.py
build:
	cd studio && python3 build.py
	cd studio && $(CXX) $(FLAGS) v13.cpp -o v13
	cd studio && $(CXX) $(FLAGS) -shared -fPIC optics.cpp -o optics.so
demo: build
	test ! -e preview
	mkdir preview
	cd preview && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=5 OMP_WAIT_POLICY=PASSIVE STUDIO_MARKS=plain python3 -B ../studio/studio16.py < ../examples/F005-studio.py
	python3 -B verify_demo.py preview/movie.mp4
