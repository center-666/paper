#include "../../reviews/paper2_stage8_deepening/submission_evidence/stage9_audit/glr.cpp"

// Stateful version of the frozen GLR loop. Only the current mark enters step.
struct Prefix {
    std::vector<double> history;
    std::vector<double> H,linear,curv,den;
    const double grid[10]={-.35,-.28,-.21,-.14,-.07,.07,.14,.21,.28,.35};
    std::vector<std::array<double,10>> suffix;
    double p=.25,q=0,r=.25;int n=0;
    void step(bool send,double z,double* result){
        double v=p+.02+(send?0:.5),k1=p/v,k2=q/v;
        double pp=p-k1*p,qq=q-k1*q,rr=r-k2*q;
        p=.94*.94*pp+2*.94*.08*qq+.08*.08*rr+.0025;
        q=.94*.03*pp+(.94*.91+.08*.03)*qq+.08*.91*rr;
        r=.03*.03*pp+2*.03*.91*qq+.91*.91*rr+.0025;
        if(send) history.push_back(z);
        const double* marks=history.data();
        std::array<double,10> incr{};
        if(send){
            den.push_back(std::log(-std::expm1(-z*z)));
            H.insert(H.end(),{0,0});linear.push_back(0);curv.push_back(0);suffix.push_back({});
            for(int j=0;j<10;++j){double x=z-grid[j];incr[j]=std::log(-std::expm1(-x*x))-den.back();}
            ++n;
        }
        for(int i=0;i<n;++i){
            double x=H[2*i],y=H[2*i+1],eta=.94*x+.08*y,shift=double(send)-eta;
            linear[i]+=z*shift/v;curv[i]+=shift*shift/v;
            H[2*i]=eta*(1-k1)+(send?k1:0);
            H[2*i+1]=.03*x+.91*y-k2*eta+(send?k2:0);
            if(send)for(int j=0;j<10;++j)suffix[i][j]+=incr[j];
        }
        if(!send)return;
        Peak grid_best;
        for(int j=0;j<10;++j)for(int i=0;i<n;++i){
            double b=grid[j];grid_best.consider(linear[i]*b-.5*curv[i]*b*b+suffix[i][j],b,i);
        }
        Peak cont=grid_best;
        std::vector<double> cuts{-.35,.35};double denom=0;
        for(int i=n-1;i>=0;--i){
            denom+=den[i];double m=marks[i];
            if(m>-.35 && m<.35)cuts.insert(std::lower_bound(cuts.begin(),cuts.end(),m),m);
            LevelCurve c{marks+i,n-i,linear[i],curv[i],2.,denom};
            Curve bound{i,n,marks,linear[i],curv[i],2.,denom,{}};
            for(size_t j=1;j<cuts.size();++j)if(cuts[j-1]<cuts[j])maximize(c,bound,i,cuts[j-1],cuts[j],cont);
        }
        double* out=result;
        for(auto peak:{grid_best,cont}){
            *out++=peak.value;*out++=peak.b*H[2*peak.onset];*out++=peak.b*H[2*peak.onset+1];
        }
    }
};
EXPORT void* create_prefix(){return new Prefix();}
EXPORT void free_prefix(void* p){delete static_cast<Prefix*>(p);}
EXPORT void step_prefix(void* p,int sent,double mark,double* result){
    static_cast<Prefix*>(p)->step(sent!=0,mark,result);
}
