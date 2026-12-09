"""Finite algebraic and numerical checks for the SIBC method review."""
from __future__ import annotations
import json
import math
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize

HERE=Path(__file__).resolve().parent

def gaussian(value, mean, variance):
    return math.exp(-0.5*(value-mean)**2/variance)/math.sqrt(2*math.pi*variance)

checks={}
normalization=[]
for S, Z, xi, offset, bias in ((.27,2.,.12,.01,.35),(.07,130.,-.08,-.01,-.25),(.4,.5,0.,0.,0.)):
    silent=(1+Z*S)**-.5*math.exp(-.5*(xi-offset)**2/(S+1/Z))
    send_integral=quad(lambda nu:gaussian(nu,bias+xi,S)*(-math.expm1(-.5*Z*(nu-bias-offset)**2)), -np.inf,np.inf,epsabs=1e-12)[0]
    normalization.append({'S':S,'Z':Z,'normalization_error':abs(silent+send_integral-1)})
checks['mixed_observation_normalization']=normalization
assert max(item['normalization_error'] for item in normalization)<1e-10

# Silent posterior moments for a scalar state and a noisy scalar observation.
mean=.3
P=.25
R=.02
Z=2.
center=-.04
S=P+R
normalizer=quad(lambda y:gaussian(y,mean,S)*math.exp(-.5*Z*(y-center)**2),-np.inf,np.inf,epsabs=1e-12)[0]
conditional_y_mean=quad(lambda y:y*gaussian(y,mean,S)*math.exp(-.5*Z*(y-center)**2),-np.inf,np.inf,epsabs=1e-12)[0]/normalizer
conditional_y_second=quad(lambda y:y*y*gaussian(y,mean,S)*math.exp(-.5*Z*(y-center)**2),-np.inf,np.inf,epsabs=1e-12)[0]/normalizer
regression=P/S
numeric_mean=mean+regression*(conditional_y_mean-mean)
numeric_variance=P-P*P/S+regression**2*(conditional_y_second-conditional_y_mean**2)
expected_gain=P/(P+R+1/Z)
expected_mean=mean+expected_gain*(center-mean)
expected_variance=(1-expected_gain)*P
checks['silent_posterior']={'mean_error':abs(numeric_mean-expected_mean),'variance_error':abs(numeric_variance-expected_variance)}
assert max(checks['silent_posterior'].values())<1e-10

# The warm reference is normalized conditional on every history.
reference_checks=[]
for t in range(12):
    alpha_previous=1/(t+1)
    alpha_current=1/(t+2)
    omega=1/((t+1)*(t+2))
    masses=np.array([.11,.23,.35,.08,.07,.19])*(t+1)
    previous=masses.mean()+alpha_previous
    integrated=((masses+omega).mean()+alpha_current)/previous
    reference_checks.append(abs(integrated-1))
assert max(reference_checks)<1e-14
checks['reference_conditional_normalization_max_error']=max(reference_checks)

# Euclidean convex projection and the l1 cap are different optimization problems.
p=np.array([2.,1.])
ray_action=p/np.abs(p).sum()
optimal_action=np.array([1.,0.])
score=lambda a:float(2*p@a-a@a)
checks['limited_ray_counterexample']={'bias':[2.,1.],'l1_cap':1.,'ray_action':ray_action.tolist(),'ray_improvement':score(ray_action),'limited_optimal_action':optimal_action.tolist(),'limited_optimal_improvement':score(optimal_action)}
assert score(optimal_action)>score(ray_action)+.2

# Formal delta=b H identity, checked over every event sequence of length 8.
A=np.array([[.94,.08],[.03,.91]])
Q=.0025*np.eye(2)
B=np.array([[.06,.01],[.02,.05]])
C=np.array([1.,0.])
bias=.35
maximum_error=0.
for event_code in range(256):
    covariance=.25*np.eye(2)
    nominal_prior=np.zeros(2)
    true_prior=np.zeros(2)
    H=np.zeros(2)
    for t in range(8):
        sent=(event_code>>t)&1
        gain=covariance[:,0]/(covariance[0,0]+R+(0 if sent else 1/Z))
        update=np.eye(2)-np.outer(gain,C)
        transition=update@A
        center=nominal_prior[0]+.005*math.sin(t)
        payload=.02*math.cos(t)+(bias if t>=3 else 0)
        nominal=nominal_prior+gain*((payload if sent else center)-nominal_prior[0])
        truth=true_prior+gain*((payload-(bias if t>=3 else 0) if sent else center)-true_prior[0])
        H=transition@H+(gain if sent and t>=3 else 0)
        maximum_error=max(maximum_error,float(np.max(np.abs(nominal-truth-bias*H))))
        control=np.array([.15,.05])
        nominal_prior=A@nominal+B@control
        true_prior=A@truth+B@control
        covariance=A@(update@covariance)@A.T+Q
checks['bias_response_all_256_event_sequences_max_error']=maximum_error
assert maximum_error<1e-12

# Long unnormalized adjoint directions can grow while the physical response stays bounded.
F=np.diag([.9,.8])
d=np.array([1.,1.])
H=np.array([.7,.4])
q0=float(d@H)
for _ in range(8):
    d=np.linalg.solve(F.T,d)
    H=F@H
checks['adjoint_silence_projection_error']=abs(float(d@H)-q0)
assert checks['adjoint_silence_projection_error']<1e-12
checks['status']='all_finite_checks_passed'
(HERE/'theory_checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
print(json.dumps(checks,ensure_ascii=False,indent=2))
