// Reconstruct the frozen receiver on archived measurements; do not simulate the plant.
// Interpose a read-only check on each accepted C++ level. A midpoint tangent
// eliminates easy segments; ambiguous segments use bisection on the analytic score.
#define maximum_level audited_level
#include "experiment_2000/replay_engine.cpp"
#undef maximum_level
extern "C" int maximum_level(int,const double*,const double*,const double*,const double*,const double*,double,double,double,int,double);
static long long tests, candidates, pieces, leaks;
static double action_error;
struct Eval {double value, slope;};
static Eval eval_score(int j,int n,const double *marks,double a,double c,double den,double z,double b){
    Eval e{a*b-c*b*b/2-den,a-c*b};
    for(int i=j;i<n;++i){
        double x=marks[i]-b, u=z*x*x/2;
        if(x==0)return {-INFINITY,NAN};
        e.value+=std::log(-std::expm1(-u));
        e.slope-=z*x/std::expm1(u);
    }
    return e;
}
extern "C" int audited_level(int n,const double *marks,const double *lin,const double *cur,
    const double *den,const double *q,double cap,double z,double spacing,int high,double cutoff){
    int level=maximum_level(n,marks,lin,cur,den,q,cap,z,spacing,high,cutoff);
    if(level==0)return 0;
    ++tests;
    double floor=level*spacing, norm=0;
    for(int j=n-1;j>=0;--j){
        norm+=den[j];
        double lo=-cap,hi=cap;
        if(q[j]>0)hi=std::min(hi,floor/q[j]);
        if(q[j]<0)lo=std::max(lo,floor/q[j]);
        if(lo>hi)continue;
        ++candidates;
        auto score=[&](double b){return eval_score(j,n,marks,lin[j],cur[j],norm,z,b);};
        if(lo==hi){++pieces;if(score(lo).value>=cutoff)++leaks;continue;}
        std::vector<double> edges{lo,hi};
        for(int k=j;k<n;++k)if(lo<marks[k]&&marks[k]<hi)edges.push_back(marks[k]);
        std::sort(edges.begin(),edges.end());
        for(size_t k=1;k<edges.size();++k){
            double l=edges[k-1],r=edges[k];
            if(l==r)continue;
            ++pieces;
            // Endpoint slopes and concavity: endpoints or a unique stationary point.
            Eval left=score(l),right=score(r);
            if(left.value>=cutoff||right.value>=cutoff){++leaks;continue;}
            if(left.slope<=0||right.slope>=0)continue;
            for(int iter=0;iter<70;++iter){
                double mid=l+(r-l)/2;
                Eval m=score(mid);
                if(m.value>=cutoff){++leaks;break;}
                if(m.value+std::abs(m.slope)*(r-l)/2 < cutoff-1e-12)break;
                if(mid==l||mid==r||iter==69){++leaks;break;}
                if(m.slope>0)l=mid;else r=mid;
            }
        }
    }
    return level;
}
API void audit_archived(double z,int steps,const double* trace,double* result){
    tests=candidates=pieces=leaks=0;action_error=0;
    Likelihood ll; Filter f;
    for(int t=0;t<steps;t++){
        const double *row=trace+width*t;
        bool sent=row[0]!=0; double m=row[1],v=f.p+.02+(sent?0:1/z);
        Vec gain=f.update(sent,m,z,t);
        ll.update(sent,m,z,v,gain);
        bool hold=sent && ll.accept(z);
        Vec a=ll.actions(hold)[0];
        for(int k=0;k<2;k++)action_error=std::max(action_error,std::abs(a[k]-row[9+k]));
        f.advance(gain,t);
    }
    result[0]=tests;result[1]=candidates;result[2]=pieces;result[3]=leaks;result[4]=action_error;
}