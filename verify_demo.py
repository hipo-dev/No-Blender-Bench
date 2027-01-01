"""Check the demo file separately from the public benchmark measurements."""
import sys
import cv2

video = cv2.VideoCapture(sys.argv[1])
if not video.isOpened() or abs(video.get(cv2.CAP_PROP_FPS) - 24) > 0.001:
    raise SystemExit("Expected a 24 fps movie")
for frame in range(120):
    ok, image = video.read()
    if not ok or image.shape != (1024, 1024, 3):
        raise SystemExit(f"Missing or malformed frame {frame}")
if video.grab():
    raise SystemExit("Unexpected additional frames")
video.release()
print("Verified 120 frames, 1024 x 1024, 24 fps")
