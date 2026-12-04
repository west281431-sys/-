import numpy as np, wave
SR=48000; DUR=15.0; N=int(SR*DUR); rng=np.random.default_rng(11)
L=np.zeros(N); R=np.zeros(N)
def env(n,d): return np.exp(-np.arange(n)/SR/d)
def lp(x,c,k=2):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=1/np.sqrt(1+(f/c)**(2*k)); return np.fft.irfft(X,len(x))
def bp(x,lo,hi):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=(1/np.sqrt(1+(lo/np.maximum(f,1))**4))/np.sqrt(1+(f/hi)**4); return np.fft.irfft(X,len(x))
def put(s,at,g=1.,pan=0.):
    i=int(at*SR)
    if i>=N: return
    s=s[:N-i]; L[i:i+len(s)]+=s*g*(1-pan)*.7; R[i:i+len(s)]+=s*g*(1+pan)*.7
def kick():
    n=int(.45*SR); t=np.arange(n)/SR; return np.tanh(np.sin(2*np.pi*np.cumsum(45+110*np.exp(-t/.035))/SR)*env(n,.18)*1.6)
def snare():
    n=int(.3*SR); return bp(rng.standard_normal(n),900,7000)*env(n,.08)*.6+np.sin(2*np.pi*190*np.arange(n)/SR)*env(n,.05)*.3
def hat():
    n=int(.06*SR); return bp(rng.standard_normal(n),6000,14000)*env(n,.015)*.35
def boom(T=2.5):
    n=int(T*SR); t=np.arange(n)/SR
    return np.tanh((np.sin(2*np.pi*np.cumsum(28+50*np.exp(-t/.25))/SR)*env(n,.8)+lp(rng.standard_normal(n),900)*env(n,.05))*1.5)*.9
def whoosh(T=.5,pk=.7):
    n=int(T*SR); x=np.arange(n)/n; a=bp(rng.standard_normal(n),300,1500); b=bp(rng.standard_normal(n),2500,9000); m=np.clip(x/pk,0,1)
    return (a*(1-m)+b*m)*np.where(x<pk,(x/pk)**2,np.exp(-(x-pk)/(1-pk)*4))*.45
def click():
    n=int(.05*SR); return bp(rng.standard_normal(n),2000,9000)*env(n,.006)*.9
def ding():
    n=int(1.5*SR); t=np.arange(n)/SR; return sum(np.sin(2*np.pi*f*t)/(k+1) for k,f in enumerate([1318,1976,2637]))*env(n,.45)*.3
def saw(f,n):
    t=np.arange(n)/SR; return sum(2*((f*(1+d)*t+rng.random())%1)-1 for d in (-.005,0,.005))/3
def note(m): return 440*2**((m-69)/12)
BPM=120; b=60/BPM
# beat from 2.6s, intro build
for k in range(int((DUR-2.6)/b)):
    t=2.6+k*b
    put(kick(),t,.8)
    if k%2==1: put(snare(),t,.55)
    put(hat(),t+b/2,.5,.3)
# bass + chord stabs
prog=[38,34,41,36]
for k in range(int((DUR-2.6)/(2*b))):
    t=2.6+k*2*b; m=prog[k%4]; n=int(2*b*SR)
    put(lp(saw(note(m),n),300)*np.minimum(np.arange(n)/400,1)*env(n,1.2),t,.35)
    put(lp(sum(saw(note(x),int(.25*SR)) for x in (m+24,m+27,m+31)),2500)*env(int(.25*SR),.1),t,.18,.2)
# intro: riser + boom
n=int(2.5*SR); x=np.arange(n)/n
put(bp(rng.standard_normal(n),800,9000)*x**2.5*.35+np.sin(2*np.pi*np.cumsum(180*2**(x*3))/SR)*x**3*.12,0.1,.8)
put(boom(),.05,.9); put(boom(),2.6,.7)
for t in (2.4,3.9,5.4,6.9,8.4): put(whoosh(),t,.8,.3)
for t in (8.6,11.0): put(boom(1.6),t,.6)
put(click(),10.38,1.0); put(ding(),10.45,.8)
fd=np.ones(N); fs=int(14.2*SR); fd[fs:]=np.linspace(1,0,N-fs)
L*=fd; R*=fd; pk=max(abs(L).max(),abs(R).max()); L=np.tanh(L/pk*1.2)*.85; R=np.tanh(R/pk*1.2)*.85
with wave.open('audio.wav','wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L,R],1)*32767).astype('<i2').tobytes())
print('ok')
