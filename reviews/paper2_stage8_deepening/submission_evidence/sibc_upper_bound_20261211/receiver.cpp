// All histories enter this routine through public observations and nominal filter coefficients.
#include "sets.cpp"
#include <chrono>
#include <array>
using Clock=std::chrono::steady_clock;
using V=std::vector<double>;
static double elapsed(Clock::time_point start){return std::chrono::duration<double,std::nano>(Clock::now()-start).count();}
static const double grid[]={-.35,-.28,-.21,-.14,-.07,.07,.14,.21,.28,.35};
static const double refs[]={-.35,-.2625,-.175,-.0875,.0875,.175,.2625,.35};
static constexpr double dx=.00025;
struct State {
    V lo,hi;
    Point d{0,0};
    bool locked=false;
};
static void intersect_direction(State& a,const V& q,Point dir,double target,bool& hold){
    V l=a.lo,u=a.hi;
    if(!a.locked){l.assign(q.size(),-.35);u.assign(q.size(),.35);}
    bool any=false;
    for(size_t j=0;j<l.size();++j){
        if(q[j]>0)l[j]=max(l[j],target/q[j]);
        else if(q[j]<0)u[j]=min(u[j],target/q[j]);
        else l[j]=INFINITY;
        any|=l[j]<=u[j];
    }
    if(!any){hold=true;return;}
    a.locked=true;a.lo.swap(l);a.hi.swap(u);a.d=dir;
}
// mode 0 = A; 1 = B; 2 = original matched to the archived reference recursion.
EXPORT void path(int mode,double eps,const double* obs,const double* coeff,double* actions,
                 double* costs,double* gates,double* audit,int true_start,double true_b){
    V marks,den,linear,curv,H,multiplicity;
    vector<std::array<double,8>> sums;
    vector<std::array<double,10>> proposals;
    std::array<double,8> suffix{};
    std::array<double,10> grid_suffix{};
    State state;
    double originalMass[6]={},refBias[]={-.07,-.14,-.35,.07,.14,.35};
    int latest=-1;
    for(int t=0;t<=607;++t){
        auto tick=Clock::now();
        const double* c=coeff+8*t;
        bool sent=obs[t*2]!=0;
        double mark=obs[t*2+1];
        if(sent){
            marks.push_back(mark);den.push_back(std::log(-std::expm1(-mark*mark)));
            multiplicity.push_back(t-latest);latest=t;linear.push_back(0);curv.push_back(0);
            H.insert(H.end(),{0,0});sums.push_back({});proposals.push_back({});
            for(int j=0;j<8;++j)suffix[j]=std::log(-std::expm1(-std::pow(mark-refs[j],2)))-den.back();
            for(int j=0;j<10;++j)grid_suffix[j]=std::log(-std::expm1(-std::pow(mark-grid[j],2)))-den.back();
        }
        int n=int(marks.size());
        double firstEta=0;
        for(int k=0;k<n;++k){
            double x=H[2*k],y=H[2*k+1],eta=.94*x+.08*y;
            if(k==0)firstEta=eta;
            double shift=double(sent)-eta;
            linear[k]+=c[0]*shift*c[1];curv[k]+=shift*shift*c[1];
            H[2*k]=c[4]*x+c[5]*y+(sent?c[2]:0);
            H[2*k+1]=c[6]*x+c[7]*y+(sent?c[3]:0);
            if(sent){
                for(int j=0;j<8;++j)sums[k][j]+=suffix[j];
                for(int j=0;j<10;++j)proposals[k][j]+=grid_suffix[j];
            }
        }
        double E=.5+.5*(607-latest)/608.;
        if(mode==2){
            E=1./(t+2);
            for(int j=0;j<6;++j){
                double b=refBias[j],s=b*(double(sent)-firstEta);
                double ln=(c[0]*s-.5*s*s)*c[1];
                if(sent)ln+=std::log(-std::expm1(-std::pow(mark-b,2)))-den.back();
                originalMass[j]=(originalMass[j]+1./((t+1.)*(t+2.)))*std::exp(ln);
                E+=originalMass[j]/6.;
            }
        }else if(sent || mode==1){
            for(int k=0;k<n;++k){
                double total=0;
                for(int j=0;j<8;++j){
                    double b=refs[j];total+=std::exp(linear[k]*b-.5*curv[k]*b*b+sums[k][j]);
                }
                E+=.5/608/8*multiplicity[k]*total;
            }
        }
        double cutoff=std::log(E)+std::log(eps);
        gates[t]=cutoff;
        bool hold=false;
        if(mode!=1 && sent && cutoff>1e-9){
            int bestK=0,bestJ=0;double highest=0;
            vector<pair<int,int>> witnesses;
            for(int j=0;j<10;++j)for(int k=0;k<n;++k){
                double b=grid[j],v=linear[k]*b-.5*curv[k]*b*b+proposals[k][j];
                if(v>highest){highest=v;bestK=k;bestJ=j;}
                if(v>cutoff+1e-9)witnesses.emplace_back(k,j);
            }
            double x=H[2*bestK]*grid[bestJ],y=H[2*bestK+1]*grid[bestJ],norm=max(std::abs(x),std::abs(y));
            if(!witnesses.empty() && norm>=1e-14){
                Point d={std::nearbyint(x/norm*1e6)/1e6,std::nearbyint(y/norm*1e6)/1e6};
                V q(n);for(int k=0;k<n;++k)q[k]=H[2*k]*d.first+H[2*k+1]*d.second;
                double step=dx*(std::abs(d.first)+std::abs(d.second)),hi=INFINITY;
                for(auto [k,j]:witnesses)hi=min(hi,q[k]*grid[j]);
                int top=max(0,int(std::floor(hi/step))+1);
                int level=maximum_level(n,marks.data(),linear.data(),curv.data(),den.data(),q.data(),.35,2,step,top,cutoff-1e-9);
                if(level)intersect_direction(state,q,d,level*step,hold);
            }
        }
        if(mode==1 && cutoff>0 && n){
            // When the relaxed threshold includes zero, retain the future-start class.
            if(cutoff>1e-9 || state.locked){
                if(!state.locked){state.lo.assign(n,-.35);state.hi.assign(n,.35);state.locked=true;}
                tighten(n,marks.data(),linear.data(),curv.data(),den.data(),2,cutoff-1e-9,
                        state.lo.data(),state.hi.data(),int(state.lo.size()));
            }
        }
        double* a=actions+2*t;
        if(state.locked && !hold && (mode!=1 || cutoff>0)){
            if(mode==1)project(int(state.lo.size()),H.data(),state.lo.data(),state.hi.data(),a);
            else{
                auto [x,y]=state.d;double s=INFINITY;
                for(size_t k=0;k<state.lo.size();++k)if(state.lo[k]<=state.hi[k]){
                    double q=H[2*k]*x+H[2*k+1]*y;
                    s=min(s,min(state.lo[k]*q,state.hi[k]*q));
                }
                if(s>0 && std::isfinite(s)){
                    double f=min(s/(x*x+y*y),1/(std::abs(x)+std::abs(y)));a[0]=f*x;a[1]=f*y;
                }
            }
        }
        costs[t]=elapsed(tick);
        // Offline diagnostics only; no value below this line feeds the recursion.
        if(state.locked){
            int id=0;double packet=-1;
            while(id<n && packet+multiplicity[id]<true_start)packet+=multiplicity[id++];
            if(true_b==0 || id>=int(state.lo.size()) || true_b<state.lo[id]-1e-12 || true_b>state.hi[id]+1e-12)audit[t]=1;
        }
    }
}
