// Likelihood level-set outer endpoints and 2D minimum-norm projection.
#include "../fixed_direction_final/path_a/projection.cpp"
#include <utility>

using std::vector;
using std::pair;
using std::min;
using std::max;
using Point = pair<double,double>;
static constexpr double resolution = 1e-10;

struct LevelCurve {
    const double *marks;
    int n;
    double a, h, z, den;
    pair<double,double> at(double b) const {
        double v=a*b-.5*h*b*b-den, s=a-h*b;
        for(int i=0;i<n;++i){
            double x=marks[i]-b;
            if(x==0) return {-INFINITY,NAN};
            double u=.5*z*x*x;
            v+=std::log(-std::expm1(-u));
            s-=z*x/std::expm1(u);
        }
        return {v,s};
    }
    // Enclose the leftmost (or rightmost) feasible point on a concave piece.
    // A discarded interval must pass a strict tangent upper test.
    bool extreme(double l,double r,double cut,bool first,double &out) const {
        double edge=first?l:r;
        if(at(edge).first>=cut){out=edge;return true;}
        double mid=l+(r-l)/2;
        auto [v,s]=at(mid);
        if(std::isfinite(s) && v+max((l-mid)*s,(r-mid)*s)<cut-1e-11) return false;
        if(r-l<=resolution || mid==l || mid==r){out=edge;return true;}
        if(first){
            if(extreme(l,mid,cut,true,out))return true;
            return extreme(mid,r,cut,true,out);
        }
        if(extreme(mid,r,cut,false,out))return true;
        return extreme(l,mid,cut,false,out);
    }
};

EXPORT void tighten(int n,const double* marks,const double* linear,const double* curv,
                    const double* logden,double z,double cutoff,double* lo,double* hi,int count){
    double den=0;
    for(int k=n-1;k>=0;--k){
        den+=logden[k];
        if(k>=count || lo[k]>hi[k])continue;
        LevelCurve c{marks+k,n-k,linear[k],curv[k],z,den};
        if(c.at(lo[k]).first>=cutoff && c.at(hi[k]).first>=cutoff) continue;
        vector<double> cuts{lo[k],hi[k]};
        for(int j=k;j<n;++j)if(marks[j]>lo[k] && marks[j]<hi[k])cuts.push_back(marks[j]);
        std::sort(cuts.begin(),cuts.end());
        double left=INFINITY,right=-INFINITY;
        for(size_t j=1;j<cuts.size();++j){
            if(c.extreme(cuts[j-1],cuts[j],cutoff,true,left)) break;
        }
        if(std::isfinite(left))for(size_t j=cuts.size()-1;j>0;--j){
            if(c.extreme(cuts[j-1],cuts[j],cutoff,false,right)) break;
        }
        lo[k]=left;hi[k]=right;
    }
}
static double cross(Point a,Point b,Point c){
    return (b.first-a.first)*(c.second-a.second)-(b.second-a.second)*(c.first-a.first);
}
static void append(vector<Point>& poly,Point p){
    while(poly.size()>1 && cross(poly[poly.size()-2],poly.back(),p)<=0)poly.pop_back();
    poly.push_back(p);
}
EXPORT void project(int n,const double* response,const double* lo,const double* hi,double* out){
    out[0]=out[1]=0;
    vector<Point> v;
    for(int i=0;i<n;++i)if(lo[i]<=hi[i]){
        for(double b:{lo[i],hi[i]})v.emplace_back(b*response[2*i],b*response[2*i+1]);
    }
    if(v.empty())return;
    std::sort(v.begin(),v.end());
    vector<Point> poly,upper;
    for(auto p:v)append(poly,p);
    for(auto i=v.rbegin();i!=v.rend();++i)append(upper,*i);
    poly.pop_back();upper.pop_back();poly.insert(poly.end(),upper.begin(),upper.end());
    if(poly.empty())poly.push_back(v.front());
    Point best=poly[0];
    double bestnorm=best.first*best.first+best.second*best.second;
    bool inside=poly.size()>=3;
    for(size_t i=0;i<poly.size();++i){
        Point a=poly[i],b=poly[(i+1)%poly.size()];
        if(cross(a,b,{0,0})<0)inside=false;
        double x=b.first-a.first,y=b.second-a.second,h=x*x+y*y;
        if(h==0)continue;
        double f=std::clamp(-(a.first*x+a.second*y)/h,0.,1.);
        Point p={a.first+f*x,a.second+f*y};
        double norm=p.first*p.first+p.second*p.second;
        if(norm<bestnorm){best=p;bestnorm=norm;}
    }
    if(inside || bestnorm==0)return;
    double scale=max(1.,std::abs(best.first)+std::abs(best.second));
    double x=best.first/scale,y=best.second/scale;
    // Conservative safeguard against degenerate or numerically ambiguous geometry.
    for(auto p:v)if(2*(p.first*x+p.second*y)<=x*x+y*y)return;
    out[0]=x;out[1]=y;
}
