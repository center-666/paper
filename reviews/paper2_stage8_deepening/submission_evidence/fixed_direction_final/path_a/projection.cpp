// Closed low-projection segments, full bias prior; no direct inversion of likelihood sets.
#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>

#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif

struct Curve {
    int k, n;
    const double *mark;
    double a, curvature, z, denominator;
    std::vector<double> cuts;

    // Upper tangent on a concave smooth segment. Unresolved comparisons fail closed.
    bool excluded(double left, double right, double threshold) const {
        for (int iteration = 0; iteration < 58; ++iteration) {
            double b = left + .5 * (right - left);
            double value = a*b - .5*curvature*b*b - denominator;
            double slope = a - curvature*b;
            for (int j = k; j < n; ++j) {
                double x = mark[j] - b;
                if (x == 0) return left == right; // log likelihood is -infinity at a trigger zero
                double h = .5*z*x*x;
                value += std::log(-std::expm1(-h));
                slope -= z*x/std::expm1(h);
            }
            if (!std::isfinite(value) || !std::isfinite(slope)) return false;
            if (value >= threshold) return false;
            double upper = value + std::max((left-b)*slope, (right-b)*slope);
            if (upper < threshold) return true;
            if (b == left || b == right) return false;
            if (slope > 0) left = b;
            else right = b;
        }
        return false;
    }

    bool passes(double projection, double floor, double cap, double threshold) const {
        double lo = -cap, hi = cap;
        if (projection > 0) hi = std::min(hi, floor/projection);
        if (projection < 0) lo = std::max(lo, floor/projection);
        if (lo > hi) return true;
        double left = lo;
        for (double point : cuts) {
            if (point <= lo) continue;
            if (point >= hi) break;
            if (!excluded(left, point, threshold)) return false;
            left = point;
        }
        return excluded(left, hi, threshold);
    }
};

// Largest numerically accepted positive level on a lattice (spacing dx in normalized units).
// Start with an upper bound from explicit feasible grid points, then intersect per-onset limits.
EXPORT int maximum_level(int n, const double* marks, const double* linear, const double* curvature,
                         const double* log_den, const double* q, double cap, double z,
                         double step, int high, double threshold) {
    double denom = 0;
    std::vector<double> cuts;
    for (int k = n-1; k >= 0 && high > 0; --k) {
        denom += log_den[k];
        if (std::abs(marks[k]) < cap) cuts.insert(std::lower_bound(cuts.begin(), cuts.end(), marks[k]), marks[k]);
        Curve c{k, n, marks, linear[k], curvature[k], z, denom, cuts};
        if (c.passes(q[k], high*step, cap, threshold)) continue;
        int low = 0;
        while (high-low > 1) {
            int middle = low + (high-low)/2;
            if (c.passes(q[k], middle*step, cap, threshold)) low = middle;
            else high = middle;
        }
        high = low;
    }
    return high;
}
