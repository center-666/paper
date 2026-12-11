// The frozen exclusion predicate and segment value/slope are reused without modification.
#include "../../reviews/paper2_stage8_deepening/submission_evidence/sibc_upper_bound_20261211/sets.cpp"
#include <array>

struct Peak {
    double value=0, b=0;
    int onset=0;
    void consider(double score,double amp,int k){
        if(score>value){value=score;b=amp;onset=k;}
    }
};

// Return an attainable maximizer (the frozen exclusion routine only needs an upper bound).
static void maximize(const LevelCurve& c,const Curve& bound,int k,double l,double r,Peak& peak){
    if(bound.excluded(l,r,peak.value-1e-10))return;
    auto left=c.at(l),right=c.at(r);
    peak.consider(left.first,l,k);peak.consider(right.first,r,k);
    if(left.second<=0 || right.second>=0)return;
    for(int j=0;j<58 && r-l>1e-13;++j){
        double mid=l+(r-l)/2;
        auto [value,slope]=c.at(mid);
        peak.consider(value,mid,k);
        if(slope>0)l=mid;else r=mid;
    }
}

// Public input only. Six outputs at each send: both scores and candidate bias response vectors.
EXPORT void glr_z(double Z,int count,const int* times,const double* marks,double* result){
    std::vector<double> H,linear,curv,den;
    const double grid[]={-.35,-.28,-.21,-.14,-.07,.07,.14,.21,.28,.35};
    std::vector<std::array<double,10>> suffix;
    double p=.25,q=0,r=.25;int n=0;
    for(int t=0;t<608 && n<count;++t){
        bool send=times[n]==t;
        double v=p+.02+(send?0:1/Z),k1=p/v,k2=q/v;
        double pp=p-k1*p,qq=q-k1*q,rr=r-k2*q;
        p=.94*.94*pp+2*.94*.08*qq+.08*.08*rr+.0025;
        q=.94*.03*pp+(.94*.91+.08*.03)*qq+.08*.91*rr;
        r=.03*.03*pp+2*.03*.91*qq+.91*.91*rr+.0025;
        double z=send?marks[n]:0;
        std::array<double,10> incr{};
        if(send){
            den.push_back(std::log(-std::expm1(-(Z/2)*z*z)));
            H.insert(H.end(),{0,0});linear.push_back(0);curv.push_back(0);suffix.push_back({});
            for(int j=0;j<10;++j){double x=z-grid[j];incr[j]=std::log(-std::expm1(-(Z/2)*x*x))-den.back();}
            ++n;
        }
        for(int i=0;i<n;++i){
            double x=H[2*i],y=H[2*i+1],eta=.94*x+.08*y,shift=double(send)-eta;
            linear[i]+=z*shift/v;curv[i]+=shift*shift/v;
            H[2*i]=eta*(1-k1)+(send?k1:0);
            H[2*i+1]=.03*x+.91*y-k2*eta+(send?k2:0);
            if(send)for(int j=0;j<10;++j)suffix[i][j]+=incr[j];
        }
        if(!send)continue;
        Peak grid_best;
        for(int j=0;j<10;++j)for(int i=0;i<n;++i){
            double b=grid[j];grid_best.consider(linear[i]*b-.5*curv[i]*b*b+suffix[i][j],b,i);
        }
        Peak cont=grid_best;
        std::vector<double> cuts{-.35,.35};double denom=0;
        for(int i=n-1;i>=0;--i){
            denom+=den[i];double m=marks[i];
            if(m>-.35 && m<.35)cuts.insert(std::lower_bound(cuts.begin(),cuts.end(),m),m);
            LevelCurve c{marks+i,n-i,linear[i],curv[i],Z,denom};
            Curve bound{i,n,marks,linear[i],curv[i],Z,denom,{}};
            for(size_t j=1;j<cuts.size();++j)if(cuts[j-1]<cuts[j])maximize(c,bound,i,cuts[j-1],cuts[j],cont);
        }
        double* out=result+6*(n-1);
        for(auto peak:{grid_best,cont}){
            *out++=peak.value;*out++=peak.b*H[2*peak.onset];*out++=peak.b*H[2*peak.onset+1];
        }
    }
}

// Metrics for every empirical threshold, reusing only public prefix computations.
EXPORT void sweep(int thresholds,const double* cutoff,const int* sent,const double* transition,
                  const double* scores,const double* points,const double* error,
                  const double* delta,double* result){
    for(int j=0;j<thresholds;++j){
        double a=0,b=0;
        double* row=result+12*j;
        std::fill(row,row+12,0.);
        row[5]=row[11]=-1.;
        for(int t=0;t<608;++t){
            const double* f=transition+4*t;
            double next_a=f[0]*a+f[1]*b, next_b=f[2]*a+f[3]*b;
            if(sent[t]){
                next_a=scores[t]>cutoff[j]?points[2*t]:0.;
                next_b=scores[t]>cutoff[j]?points[2*t+1]:0.;
            }
            double scale=std::max(1.,std::abs(next_a)+std::abs(next_b));
            a=next_a/scale;b=next_b/scale;
            // Record the actual published displacement without feeding its rounding back.
            double m0=error[4*t+2],m1=error[4*t+3];
            double actual_a=m0-(m0-a),actual_b=m1-(m1-b);
            double x=error[4*t]-actual_a,y=error[4*t+1]-actual_b;
            double mse=x*x+y*y;
            double improvement=(2*delta[2*t]-actual_a)*actual_a+
                               (2*delta[2*t+1]-actual_b)*actual_b;
            for(int h=0;h<2;++h){
                if(h==0 && (t<50 || t>561))continue;
                double* p=row+6*h;
                p[0]+=mse/(h==0?512:608);
                p[1]+=improvement;
                p[2]=std::max(p[2],improvement< -1e-10?1.:0.);
                p[3]=std::max(p[3],-improvement);
                p[4]+=std::max(0.,-improvement);
                if(p[5]<0 && (actual_a!=0 || actual_b!=0))p[5]=t;
            }
        }
    }
}
