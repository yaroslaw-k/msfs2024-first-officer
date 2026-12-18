import sys,time
sys.path.insert(0,'.')
from fo_input import InputEvents
ie=InputEvents(); n=sys.argv[1]; v=float(sys.argv[2])
t=time.time()
while time.time()-t<(float(sys.argv[3]) if len(sys.argv)>3 else 3): ie.set(n,v); time.sleep(0.1)
print("held",n,v)
