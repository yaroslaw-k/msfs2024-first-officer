"""Ramp an input event from A to B over S seconds (emulates dragging/holding a lever)."""
import sys, time
sys.path.insert(0, '.')
from fo_input import InputEvents
ie = InputEvents(); n = sys.argv[1]; a, b, s = map(float, sys.argv[2:5])
steps = int(s / 0.05)
for i in range(steps + 1):
    ie.set(n, a + (b - a) * i / steps); time.sleep(0.05)
print("ramp", n, a, "->", b)
