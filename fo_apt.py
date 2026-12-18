import sys,ctypes,struct,time,math
from ctypes import *
d=WinDLL(r"Y:\singularity_loop\cj4-copilot\sdk\SimConnect.dll"); h=c_void_p()
d.SimConnect_AddToFacilityDefinition.argtypes=[c_void_p,c_uint32,c_char_p]
d.SimConnect_RequestFacilityData.argtypes=[c_void_p,c_uint32,c_uint32,c_char_p,c_char_p]
d.SimConnect_GetNextDispatch.argtypes=[c_void_p,POINTER(c_void_p),POINTER(c_uint32)]
d.SimConnect_Close.argtypes=[c_void_p]
print("open",d.SimConnect_Open(byref(h),b"FO apt",None,0,None,0))
for s in "OPEN AIRPORT,LATITUDE,LONGITUDE,ALTITUDE,MAGVAR,OPEN RUNWAY,LATITUDE,LONGITUDE,ALTITUDE,HEADING,LENGTH,WIDTH,PRIMARY_NUMBER,PRIMARY_DESIGNATOR,CLOSE RUNWAY,CLOSE AIRPORT".split(","):
    r=d.SimConnect_AddToFacilityDefinition(h,1,s.encode())
    if r: print(s,r)
print("req",d.SimConnect_RequestFacilityData(h,1,1,sys.argv[1].encode(),b""))
t=time.time()
while time.time()-t<6:
    p=c_void_p();n=c_uint32()
    if d.SimConnect_GetNextDispatch(h,byref(p),byref(n))or not p.value: time.sleep(.02);continue
    b=string_at(p.value,n.value); i=struct.unpack_from("<I",b,8)[0]
    if i==1: print("EXC",struct.unpack_from("<III",b,12)); continue
    if i==2 or len(b)<40: print("id",i,len(b)); continue
    ty=struct.unpack_from("<I",b,24)[0]; x=b[40:]
    if len(x)>=40 and ty==1:
        la,lo,al,hd,L,W,num,des=struct.unpack_from("<dddfffii",x)
        print("RWY",num,des,"ctr",la,lo,"alt ft",al*3.28084,"hdgT",hd,"len ft",L*3.28084,"w",W*3.28084)
        for k,a in(("primary",hd+180),("secondary",hd)):
            print("  thr",k,la+L/2*math.cos(math.radians(a))/111120,lo+L/2*math.sin(math.radians(a))/(111320*math.cos(math.radians(la))))
    elif ty==0 and len(x)>=28: print("APT",struct.unpack_from("<dddf",x))
    else: print("id",i,ty,len(b))
d.SimConnect_Close(h)
