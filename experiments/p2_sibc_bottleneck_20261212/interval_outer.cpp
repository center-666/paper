#include "../p2_final_baselines_20261212/native.cpp"

struct SegmentBuffer {
    std::vector<std::pair<double,double>> segments;
    int unresolved=0;
    bool overflow=false;
    void add(double l,double r){segments.emplace_back(l,r);}
};

static void collect_level_set(const LevelCurve& curve,const Curve& bound,double left,double right,double cutoff,
                              int& budget,SegmentBuffer& out,double resolution){
    if(budget<=0){out.add(left,right);out.unresolved++;out.overflow=true;return;}
    --budget;
    double fleft=curve.at(left).first,fright=curve.at(right).first;
    // A concave likelihood lies above its endpoint chord.
    if(fleft>=cutoff && fright>=cutoff){out.add(left,right);return;}
    if(bound.excluded(left,right,cutoff))return;
    if(right-left<=resolution || left==right){out.add(left,right);out.unresolved++;return;}
    double middle=left+(right-left)/2;
    if(middle==left || middle==right){out.add(left,right);out.unresolved++;return;}
    collect_level_set(curve,bound,left,middle,cutoff,budget,out,resolution);
    collect_level_set(curve,bound,middle,right,cutoff,budget,out,resolution);
}

// Outward diagnostic approximation, not an online safety certificate.
// Every unresolved box is retained. Output triples are onset index and endpoints.
EXPORT int outer_likelihood_intervals(int n,const double* marks,const double* linear,const double* curvature,
                                      const double* log_den,double z,double cutoff,double cap,
                                      double resolution,int budget,double* triples,int capacity,
                                      int* unresolved,int* overflow){
    int count=0;*unresolved=0;*overflow=0;double denominator=0;
    for(int k=n-1;k>=0;--k){
        denominator+=log_den[k];
        std::vector<double> cuts{-cap,cap};
        for(int j=k;j<n;++j)
            if(marks[j]>-cap && marks[j]<cap)
                cuts.insert(std::lower_bound(cuts.begin(),cuts.end(),marks[j]),marks[j]);
        LevelCurve likelihood{marks+k,n-k,linear[k],curvature[k],z,denominator};
        Curve upper{k,n,marks,linear[k],curvature[k],z,denominator,{}};
        SegmentBuffer result;int remaining=budget;
        for(size_t j=1;j<cuts.size();++j)
            if(cuts[j-1]<cuts[j])
                collect_level_set(likelihood,upper,cuts[j-1],cuts[j],cutoff,remaining,result,resolution);
        *unresolved+=result.unresolved;*overflow+=int(result.overflow);
        for(auto [left,right]:result.segments){
            if(count>=capacity){*overflow+=1;return count;}
            triples[3*count]=double(k);triples[3*count+1]=left;triples[3*count+2]=right;++count;
        }
    }
    return count;
}
