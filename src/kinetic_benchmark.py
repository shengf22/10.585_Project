"""Matched raw-rise benchmarks with a common low-fraction timing anchor.

The anchor is the model's 5% time, not a thermodynamic nucleation time.
Gompertz has no finite zero-onset; a common anchor avoids treating its
inflection time as an Avrami origin. No curve is calibrated crystalline fraction.
"""
import numpy as np
from scipy.optimize import least_squares, minimize

MODELS=('first_order','avrami','gompertz')
ANCHOR_FRACTION=.05


def shape_factor(model,n=1.):
    if model=='gompertz':return np.log(-np.log(.1))-np.log(-np.log(.9))
    n=n if model=='avrami' else 1.
    return np.log(10)**(1/n)-(-np.log(.9))**(1/n)


def rise_curve(t,log_width,anchor,model,n=1.):
    width=np.exp(log_width);tau=width/shape_factor(model,n)
    if model=='gompertz':
        inflection=anchor+tau*np.log(-np.log(ANCHOR_FRACTION))
        z=np.clip(-(np.asarray(t)-inflection)/tau,-700,7)
        return np.exp(-np.exp(z))
    n=n if model=='avrami' else 1.
    origin=anchor-tau*(-np.log(1-ANCHOR_FRACTION))**(1/n)
    u=np.maximum((np.asarray(t)-origin)/tau,0)
    v=np.exp(np.minimum(n*np.log(np.maximum(u,1e-300)),np.log(700)))
    return np.where(u>0,-np.expm1(-v),0.)


def ar_whiten(values,rho):
    """Exact stationary AR(1) innovations, including the initial observation."""
    v=np.asarray(values,float)
    return np.r_[np.sqrt(1-rho*rho)*v[0],v[1:]-rho*v[:-1]]


def fit_rise(trace,model,error='iid',free_anchor=True,seed=None,max_nfev=180,reference=None):
    t=np.asarray(trace['t']);y=(np.asarray(trace['y'])-trace['baseline'])/trace['scale']
    N=len(y);duration=max(t[-1]-t[0],1/3)
    lo=[np.log(.2/3)];hi=[np.log(10*duration)]
    if free_anchor:lo.append(trace['origin_lower']);hi.append(trace['origin_upper'])
    if model=='avrami':lo.append(.25);hi.append(10.)
    lo=np.asarray(lo);hi=np.asarray(hi)
    def unpack(x):
        anchor=x[1] if free_anchor else trace['origin']
        n=x[1+int(free_anchor)] if model=='avrami' else 1.
        return float(x[0]),float(anchor),float(n)
    def evaluate(x,rho=0):
        w,a,n=unpack(x)
        f=rise_curve(t,w,a,model,n)
        fw=ar_whiten(f,rho);yw=ar_whiten(y,rho)
        amplitude=max(0,float(fw@yw)/max(float(fw@fw),1e-30))
        residual=amplitude*f-y
        return ar_whiten(residual,rho),amplitude*f,amplitude
    starts=[]
    for n in ([1.,3.,6.,9.8] if model=='avrami' and max_nfev>180 else [1.,3.,6.] if model=='avrami' else [1.]):
        v=[np.log(max(trace['optical_width_s'],.3))]
        if free_anchor:v.append((trace['origin_lower']+trace['origin_upper'])/2)
        if model=='avrami':v.append(n)
        starts.append(np.clip(v,lo+1e-7,hi-1e-7))
    if seed is not None:
        v=[seed['log_width']]
        if free_anchor:v.append(seed['anchor_relative_s'])
        if model=='avrami':v.append(seed['n'])
        starts.insert(0,np.clip(v,lo+1e-7,hi-1e-7))
        starts=starts[:1]  # saved multi-start iid solution initializes AR likelihood
    if reference is not None and model=='avrami':
        v=[reference['log_width']]
        if free_anchor:v.append(reference['anchor_relative_s'])
        v.append(1.)
        starts.append(np.clip(v,lo+1e-7,hi-1e-7))
    best=None
    if error=='iid':
        for start in starts:
            r=least_squares(lambda x:evaluate(x)[0],start,bounds=(lo,hi),max_nfev=max_nfev,
                ftol=1e-8,xtol=1e-8,gtol=1e-8)
            score=float(r.fun@r.fun)
            if np.isfinite(score) and (best is None or score<best[0]):best=(score,r.x,bool(r.success))
        score,x,converged=best;rho=0.
    elif error=='ar1':
        bounds=list(zip(lo,hi))+[(-.95,.95)]
        def objective(p):
            e,_,_=evaluate(p[:-1],p[-1]);sse=max(float(e@e),1e-30)
            return N*np.log(sse/N)-np.log1p(-p[-1]**2)
        trials=[(starts[0],.5),(starts[0],.9)]
        if reference is not None and model=='avrami':trials.append((starts[-1],reference['rho']))
        for start,initial_rho in trials:
            r=minimize(objective,np.r_[start,initial_rho],method='L-BFGS-B',bounds=bounds,
                options={'maxiter':max(220,max_nfev),'ftol':1e-10,'gtol':1e-5,'maxls':35})
            if np.isfinite(r.fun) and (best is None or r.fun<best[0]):best=(float(r.fun),r.x,bool(r.success))
        score,p,converged=best;x=p[:-1];rho=float(p[-1])
    else:raise ValueError(error)
    innovation,prediction,amplitude=evaluate(x,rho)
    residual=prediction-y
    widthlog,anchor,n=unpack(x);width=float(np.exp(widthlog));tau=width/shape_factor(model,n)
    if model=='gompertz':
        inflection=anchor+tau*np.log(-np.log(ANCHOR_FRACTION))
        t50=inflection-tau*np.log(-np.log(.5));origin=np.nan
    else:
        nn=n if model=='avrami' else 1.
        origin=anchor-tau*(-np.log(.95))**(1/nn)
        t50=origin+tau*np.log(2)**(1/nn)
    sse=max(float(innovation@innovation),1e-30)
    minus2ll=N*(np.log(2*np.pi)+1+np.log(sse/N))-np.log1p(-rho*rho)
    k=len(x)+1+1+int(error=='ar1') # shape/timing, amplitude, innovation variance, rho
    aic=minus2ll+2*k;aicc=aic+2*k*(k+1)/(N-k-1) if N>k+1 else np.nan
    def lag(v):return float(np.corrcoef(v[:-1],v[1:])[0,1]) if np.std(v)>1e-12 else np.nan
    bounds_active=bool(np.any(np.minimum(x-lo,hi-x)/np.maximum(hi-lo,1e-12)<.001))
    return dict(model=model,error=error,converged=converged,n_observations=N,k=k,log_width=widthlog,
        width_s=width,anchor_relative_s=anchor,anchor_nominal_s=(31+trace['start'])/3+anchor,
        t50_nominal_s=(31+trace['start'])/3+t50,optical_origin_nominal_s=(31+trace['start'])/3+origin,
        tau_s=tau,n=n if model=='avrami' else np.nan,amplitude=amplitude*trace['scale'],
        rho=rho,rho_at_bound=abs(rho)>.949,parameter_bound_active=bounds_active,
        normalized_RMSE=float(np.sqrt(np.mean(residual**2))),residual_lag1=lag(residual),
        innovation_lag1=lag(innovation),AICc=aicc,BIC=minus2ll+k*np.log(N),
        prediction=trace['baseline']+prediction*trace['scale'])
