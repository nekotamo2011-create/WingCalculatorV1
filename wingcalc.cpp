
#include <cmath>

#if defined(_WIN32)
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

static const double G0 = 9.80665, R = 287.05287, T0 = 288.15, P0 = 101325.0;
static const double L = -0.0065, H_TROP = 11000.0, H_MAX = 20000.0;
static const double PI = 3.14159265358979323846;


API void atmosphere(double h, double dT, double* out) {
    if (h < 0) h = 0;
    if (h > H_MAX) h = H_MAX;
    double Ti, p;
    if (h <= H_TROP) {
        Ti = T0 + L * h;
        p = P0 * std::pow(Ti / T0, -G0 / (L * R));
    } else {
        double T11 = T0 + L * H_TROP;
        double p11 = P0 * std::pow(T11 / T0, -G0 / (L * R));
        Ti = T11;
        p = p11 * std::exp(-G0 * (h - H_TROP) / (R * T11));
    }
    double T = Ti + dT;
    double rho = p / (R * T);
    out[0] = T; out[1] = p; out[2] = rho;
    out[3] = rho / (P0 / (R * T0));
    out[4] = std::sqrt(1.4 * R * T);
}


API double air_density(double h, double dT) {
    double o[5];
    atmosphere(h, dT, o);
    return o[2];
}


API double density_altitude(double rho) {
    double lo = 0, hi = H_MAX;
    if (rho >= air_density(0, 0)) return 0;
    if (rho <= air_density(H_MAX, 0)) return H_MAX;
    for (int i = 0; i < 80; ++i) {
        double mid = 0.5 * (lo + hi);
        if (air_density(mid, 0) > rho) lo = mid; else hi = mid;
    }
    return 0.5 * (lo + hi);
}


API void wing_geometry(double b, double cr, double ct, double sweepLE, double* out) {
    double S = 0.5 * b * (cr + ct);
    double lam = ct / cr;
    double mac = (2.0 / 3.0) * cr * (1 + lam + lam * lam) / (1 + lam);
    double ymac = (b / 6.0) * (1 + 2 * lam) / (1 + lam);
    double tLE = std::tan(sweepLE * PI / 180.0);
    double xmac = ymac * tLE;
    double half = b / 2.0;
    double dc = (cr - ct) / half;
    out[0] = S; out[1] = lam; out[2] = mac; out[3] = ymac;
    out[4] = b * b / S; out[5] = xmac; out[6] = S / b;
    out[7] = std::atan(tLE - 0.25 * dc) * 180.0 / PI;
    out[8] = std::atan(tLE - 0.50 * dc) * 180.0 / PI;
}


API double wing_loading_kg(double mass, double S) { return mass / S; }


API double stall_speed(double mass, double S, double rho, double clmax) {
    return std::sqrt(2.0 * mass * G0 / (rho * S * clmax));
}


API double induced_cd(double cl, double e, double ar) {
    return cl * cl / (PI * e * ar);
}


API double required_cl(double mass, double S, double rho, double V) {
    return 2.0 * mass * G0 / (rho * V * V * S);
}
