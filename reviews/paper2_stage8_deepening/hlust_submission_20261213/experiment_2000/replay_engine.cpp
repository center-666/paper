#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <limits>
#include <vector>

#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

extern "C" int maximum_level(int, const double*, const double*, const double*,
    const double*, const double*, double, double, double, int, double);
extern "C" void glr_z(double,int,int,const int*,const double*,double*);

namespace {
constexpr double cap = .35, guard = 1e-9;
constexpr int width = 20;
using Vec = std::array<double,2>;
using Clock = std::chrono::steady_clock;
double dot(Vec a, Vec b) { return a[0]*b[0]+a[1]*b[1]; }
double l1(Vec a) { return std::abs(a[0])+std::abs(a[1]); }
Vec clip(Vec a) { double s=std::max(1.,l1(a)); return {a[0]/s,a[1]/s}; }
Vec predict(Vec x) { return {.94*x[0]+.08*x[1],.03*x[0]+.91*x[1]}; }
Vec input(int t) {
    double u=t%120<60?.15:.08;
    return {.06*u+.01*.05,.02*u+.05*.05};
}
double trigger_log(double mark,double z) {return std::log(-std::expm1(-.5*z*mark*mark));}

struct Filter {
    Vec x{};
    double p=.25,q=0,r=.25;
    Vec update(bool sent,double mark,double scale,int t) {
        double variance=p+.02+(sent?0:1/scale);
        Vec k={p/variance,q/variance};
        if(sent) for(int i=0;i<2;++i) x[i]+=k[i]*mark;
        return k;
    }
    void advance(Vec k,int t) {
        double pp=p-k[0]*p,qq=q-k[0]*q,rr=r-k[1]*q;
        p=.94*.94*pp+2*.94*.08*qq+.08*.08*rr+.0025;
        q=.94*.03*pp+(.94*.91+.08*.03)*qq+.08*.91*rr;
        r=.03*.03*pp+2*.03*.91*qq+.91*.91*rr+.0025;
        x=predict(x);
        Vec u=input(t);
        for(int i=0;i<2;++i)x[i]+=u[i];
    }
};

Vec transition(Vec x,Vec k) {
    Vec y=predict(x);
    return {y[0]*(1-k[0]),y[1]-k[1]*y[0]};
}

struct Interval { int j; double lo,hi; };

struct Likelihood {
    std::vector<Vec> response;
    std::vector<double> marks,den,linear,curvature;
    std::vector<std::array<double,41>> trigger;
    std::array<double,41> ref{},log_weight{};
    std::vector<Interval> kept;
    Vec direction{};
    int point_index=0;
    double point_bias=0;
    explicit Likelihood() {
        for(int i=0;i<41;++i)ref[i]=cap*(i-20)/20;
        for(int l=-5;l<=5;++l)ref[20+4*l]=.07*l;
        double sum=0;
        for(int i=0;i<41;++i){
            log_weight[i]=ref[i]*ref[i]*(i==0||i==40?.5:1.);
            sum+=log_weight[i];
        }
        for(double &weight:log_weight)weight=std::log(weight/sum);
    }
    void update(bool sent,double mark,double z,double variance,Vec k) {
        std::array<double,41> incr{};
        if(sent){
            marks.push_back(mark); den.push_back(trigger_log(mark,z));
            response.push_back({}); linear.push_back(0); curvature.push_back(0);
            trigger.push_back({});
            for(int i=0;i<41;++i)if(i!=20)incr[i]=trigger_log(mark-ref[i],z)-den.back();
        }
        for(size_t j=0;j<response.size();++j){
            double eta=predict(response[j])[0], shift=double(sent)-eta;
            if(sent)linear[j]+=mark*shift/variance;
            curvature[j]+=shift*shift/variance;
            response[j]=transition(response[j],k);
            if(sent){
                for(int i=0;i<2;++i)response[j][i]+=k[i];
                for(int i=0;i<41;++i)trigger[j][i]+=incr[i];
            }
        }
    }
    double score(int j,int i) const {
        double b=ref[i];
        return b*(linear[j]-.5*b*curvature[j])+trigger[j][i];
    }
    bool accept(double z) {
        int n=int(marks.size());
        double log_sum=std::log(4./(n+4.));
        double best=0;
        int picked=0, amplitude=0;
        std::vector<std::array<double,10>> scores(n);
        for(int j=0;j<n;++j){
            double probability=4./((j+4.)*(j+5.));
            int grid=0;
            for(int i=0;i<41;++i){
                if(i==20)continue;
                double v=score(j,i);
                double term=std::log(probability)+log_weight[i]+v;
                double maximum=std::max(log_sum,term);
                log_sum=maximum+std::log1p(std::exp(std::min(log_sum,term)-maximum));
                if(i%4==0){
                    scores[j][grid++]=v;
                    if(v>best){best=v;picked=j;amplitude=i;}
                }
            }
        }
        double h=log_sum+std::log(.01);
        if(!std::isfinite(h)||h<=guard||best<=h+guard)return false;
        double b=ref[amplitude];
        Vec d=response[picked];
        double norm=std::hypot(d[0],d[1]);
        if(norm<=1e-14)return false;
        for(double &x:d)x=std::copysign(1.,b)*x/norm;
        std::vector<double> projection(n);
        double upper=std::numeric_limits<double>::infinity();
        for(int j=0;j<n;++j){
            projection[j]=dot(d,response[j]);
            int grid=0;
            for(int i=0;i<41;i+=4)if(i!=20){
                if(scores[j][grid]>h+guard)upper=std::min(upper,ref[i]*projection[j]);
                ++grid;
            }
        }
        double spacing=.00025*l1(d);
        int hi=std::max(0,int(std::floor(upper/spacing))+1);
        int level=maximum_level(n,marks.data(),linear.data(),curvature.data(),den.data(),
            projection.data(),cap,z,spacing,hi,h-guard);
        if(level<=0)return false;

        std::vector<Interval> intervals=kept;
        if(intervals.empty())for(int j=0;j<n;++j)intervals.push_back({j,-cap,cap});
        std::vector<Interval> remaining;
        for(auto entry:intervals){
            double q=projection[entry.j], lower=spacing*level;
            if(q>0)entry.lo=std::max(entry.lo,lower/q);
            else if(q<0)entry.hi=std::min(entry.hi,lower/q);
            else continue;
            if(entry.lo<=entry.hi)remaining.push_back(entry);
        }
        if(remaining.empty())return true;
        kept=std::move(remaining);
        direction=d;
        point_index=picked;
        point_bias=b;
        return false;
    }
    std::array<Vec,2> actions(bool hold) const {
        if(hold||kept.empty())return {};
        double s=std::numeric_limits<double>::infinity();
        for(auto [j,lo,hi]:kept){double q=dot(direction,response[j]);s=std::min(s,std::min(lo*q,hi*q));}
        if(s<=0)return {};
        double limit=1/l1(direction);
        double lambda=std::min(s,limit);
        double point=std::clamp(point_bias*dot(direction,response[point_index]),0.,limit);
        return {Vec{lambda*direction[0],lambda*direction[1]},Vec{point*direction[0],point*direction[1]}};
    }
};

struct Augmented {
    double mean[3]{};
    double cov[3][3]{{.25,0,0},{0,.25,0},{0,0,1e-4}};
    Vec step(bool sent,double center,double value,double z,int t) {
        double y=sent?value:center;
        double prior=mean[0]+(sent?mean[2]:0);
        double v=cov[0][0]+.02+(sent?2*cov[0][2]+cov[2][2]:1/z);
        double cross[3],post[3][3];
        for(int i=0;i<3;++i)cross[i]=cov[i][0]+(sent?cov[i][2]:0);
        for(int i=0;i<3;++i){
            mean[i]+=cross[i]*(y-prior)/v;
            for(int j=0;j<3;++j)post[i][j]=cov[i][j]-cross[i]*cross[j]/v;
        }
        if(sent){
            double err=y-center-mean[2], noise=post[2][2]+1/z;
            double log_silent=-.5*(std::log1p(z*post[2][2])+err*err/noise);
            double event=-std::expm1(log_silent), ratio=std::exp(log_silent)/event;
            double col[3]={post[0][2],post[1][2],post[2][2]};
            for(int i=0;i<3;++i){
                mean[i]-=ratio*col[i]*err/noise;
                for(int j=0;j<3;++j)
                    post[i][j]+=ratio*col[i]*col[j]/noise*(1-err*err/(noise*event));
            }
        }
        Vec out={mean[0],mean[1]}, next=predict(out), u=input(t);
        mean[0]=next[0]+u[0];mean[1]=next[1]+u[1];
        const double mat[3][3]{{.94,.08,0},{.03,.91,0},{0,0,1}};
        for(int i=0;i<3;++i)for(int j=0;j<3;++j){
            cov[i][j]=i==j?(i==2?1e-4:.0025):0;
            for(int k=0;k<3;++k)for(int l=0;l<3;++l)cov[i][j]+=mat[i][k]*post[k][l]*mat[j][l];
        }
        return out;
    }
};
}

API void simulate(double z,int steps,int onset,double b,const double* noise,double* out,int mode){
    Filter filter;
    Augmented augmented;
    Likelihood ll;
    Vec state={.5*noise[0],.5*noise[1]}, bias{};
    for(int t=0;t<steps;++t){
        const double* n=noise+2+4*t;
        double center=filter.x[0], m=state[0]+std::sqrt(.02)*n[0];
        bool sent=n[1]>std::exp(-z*(m-center)*(m-center)/2);
        double payload=sent?m+(t>=onset?b:0):center;
        double mark=payload-center,variance=filter.p+.02+(sent?0:1/z);
        auto begin=Clock::now();
        Vec k=filter.update(sent,mark,z,t);
        std::array<Vec,2> a{};
        if(mode!=0){
            ll.update(sent,mark,z,variance,k);
            bool hold=sent&&ll.accept(z);
            a=ll.actions(hold);
        }
        Vec nominal=filter.x;
        filter.advance(k,t);
        auto elapsed=std::chrono::duration<double,std::micro>(Clock::now()-begin).count();
        bias=transition(bias,k);
        if(sent&&t>=onset)for(int i=0;i<2;++i)bias[i]+=k[i]*b;
        double* row=out+width*t;
        row[0]=sent; row[1]=mark; row[2]=elapsed;
        for(int i=0;i<2;++i){
            row[3+i]=nominal[i]-state[i]; row[5+i]=bias[i]; row[7+i]=k[i];
            row[9+i]=a[0][i];row[11+i]=a[1][i];
        }
        row[13]=dot(a[0],a[0]);
        if(mode==1){
            Vec af=augmented.step(sent,center,payload,z,t);
            Vec adjustment=clip({nominal[0]-af[0],nominal[1]-af[1]});
            row[14]=adjustment[0];row[15]=adjustment[1];
        }
        Vec next=predict(state),u=input(t);
        for(int i=0;i<2;++i)state[i]=next[i]+u[i]+.05*n[i+2];
    }
}

API void point_filter(double z,int steps,const double* in,double cutoff,double stricter,double* out){
    std::vector<int> times;
    std::vector<double> marks;
    for(int t=0;t<steps;++t)if(in[t*width]){
        times.push_back(t);
        marks.push_back(in[t*width+1]);
    }
    std::vector<double> peaks(6*times.size());
    if(!times.empty())glr_z(z,steps,int(times.size()),times.data(),marks.data(),peaks.data());
    Vec a{},strict{};
    size_t j=0;
    for(int t=0;t<steps;++t){
        const double* row=in+width*t;
        Vec k={row[7],row[8]};
        a=transition(a,k); strict=transition(strict,k);
        if(row[0]){
            const double* p=&peaks[6*j+3];
            out[5*t]=p[0];
            Vec candidate={p[1],p[2]};
            a=p[0]>cutoff?candidate:Vec{};
            strict=p[0]>stricter?candidate:Vec{};
            ++j;
        }
        Vec c=clip(a),s=clip(strict);
        out[5*t+1]=c[0];out[5*t+2]=c[1];
        out[5*t+3]=s[0];out[5*t+4]=s[1];
    }
}
