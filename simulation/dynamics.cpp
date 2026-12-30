// MK1 free-base multibody screening solver. SI. X forward, Y left, Z up.
// A custom velocity-impulse integrator, not a calibrated servo or foot model.
#include <algorithm>
#include <array>
#include <cassert>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using namespace std;
constexpr double deg = 3.141592653589793 / 180, L = .21297, H = .25357, B = .0325, A = .016,
                 g = 9.80665;
constexpr int N = 10;
struct V {
  double x = 0, y = 0, z = 0;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(double b) const { return {x * b, y * b, z * b}; }
  double dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const { return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x}; }
  double norm() const { return sqrt(dot(*this)); }
};
const V X{1, 0, 0}, Y{0, 1, 0}, Z{0, 0, 1};
struct Rot {
  V x = X, y = Y, z = Z;
  V operator*(V a) const { return x * a.x + y * a.y + z * a.z; }
  Rot rotY(double a) const {
    return {x * cos(a) + z * sin(a), y, z * cos(a) - x * sin(a)};
  } // about minus Y
  void advance(V v) {
    double a = v.norm();
    if (a < 1.e-15)
      return;
    V n = v * (1 / a);
    double c = cos(a), s = sin(a);
    auto f = [&](V b) { return b * c + n.cross(b) * s + n * ((1 - c) * n.dot(b)); };
    x = f(x);
    y = f(y);
    z = f(z);
  }
};
using Vec = array<double, N>;
using Mat = array<Vec, N>;
double dot(const Vec &a, const Vec &b) {
  double t = 0;
  for (int i = 0; i < N; i++)
    t += a[i] * b[i];
  return t;
}
void add(Vec &a, const Vec &b, double m) {
  for (int i = 0; i < N; i++)
    a[i] += m * b[i];
}
Vec mul(const Mat &M, const Vec &v) {
  Vec o;
  for (int i = 0; i < N; i++)
    o[i] = dot(M[i], v);
  return o;
}
Mat inverse(Mat m) {
  Mat a{};
  for (int i = 0; i < N; i++)
    a[i][i] = 1;
  for (int i = 0; i < N; i++) {
    double k = m[i][i];
    assert(k > 0);
    for (int j = 0; j < N; j++) {
      m[i][j] /= k;
      a[i][j] /= k;
    }
    for (int j = 0; j < N; j++)
      if (i != j) {
        double v = m[j][i];
        add(m[j], m[i], -v);
        add(a[j], a[i], -v);
      }
  }
  return a;
}
double clamp1(double x) { return clamp(x, 0., 1.); }
double ease(double u) {
  u = clamp1(u);
  return u * u * u * (10 + u * (-15 + 6 * u));
}
double crank(double q) {
  const double r = .0572 + q, d = .01755, c = .023, rod = hypot(.0572, d - c), l = hypot(r, d);
  return atan2(r, d) - acos(clamp((l * l + c * c - rod * rod) / (2 * l * c), -1., 1.));
}
struct Setup {
  string id, mode;
  int E, smart, n, iter, number;
  double mass, mu, angle, lift, T, dt, offset, h0, skew, derate, kground, slope, delay, lash,
      err, kservo, tilt, fault;
};
struct State {
  V p;
  Rot r;
  Vec v{}, q{};
};
struct Point {
  V r, arm;
  int joint = -1;
  bool spins = false;
  V lin[N]{}, ang[N]{};
  void init(V rr, V aa, int j, bool spin, const Rot &R) {
    r = rr;
    arm = aa;
    joint = j;
    spins = spin;
    lin[0] = X;
    lin[1] = Y;
    lin[2] = Z;
    lin[3] = X.cross(r);
    lin[4] = Y.cross(r);
    lin[5] = Z.cross(r);
    ang[3] = X;
    ang[4] = Y;
    ang[5] = Z;
    if (j >= 0) {
      lin[j] = R.z;
      lin[j + 1] = arm.cross(R.y);
      if (spin)
        ang[j + 1] = R.y * (-1);
    }
  }
  Vec axis(V e) const {
    Vec a;
    for (int i = 0; i < N; i++)
      a[i] = lin[i].dot(e);
    return a;
  }
};
struct Contact {
  Vec J[3], P[3];
  double l[3]{}, diag[3], bias, c;
  int side;
};
struct Output {
  double peakTilt = 0, peakRoll = 0, peakT[2]{}, peakV[2]{}, peakForce = 0, depth = 0, slip = 0,
         over = 0, energy = 0, ref = 0, sat = 0, flight = 0, err = 0, speed = 0, rms[4]{},
         minq = 0, maxq = 0;
};
// Smooth phase targets. Body displacement emerges from contact forces.
double desired(Setup &s, double x, Vec &u) {
  double p = x >= s.n ? 1 : max(0., x - floor(max(x, 0.)));
  int dir = s.mode == "reverse" ? -1 : 1;
  double a = s.angle * deg, ang = 0, h = 0, cy = 0, travel = 0;
  double b[2]{}, lift[2]{};
  if (s.mode == "still") {
  } else if (s.mode == "test") {
    lift[0] = s.lift * (ease(p / .16) - ease((p - .16) / .17));
    lift[1] = s.lift * (ease((p - .33) / .16) - ease((p - .49) / .17));
    cy = s.lift * (ease((p - .66) / .17) - ease((p - .83) / .17));
  } else if (s.mode == "counter" || s.mode == "wave") {
    bool w = s.mode == "wave";
    double m = w ? .46 : 1, a1 = min(16 * deg, a * (w ? 1.6 : 1.35));
    double f1 = ease((p - .14) / .18), f2 = ease((p - .32) / (w ? .22 : .23)),
           f3 = ease((p - (w ? .54 : .55)) / (w ? .19 : .22)),
           f4 = ease((p - (w ? .73 : .77)) / (w ? .15 : .13));
    ang = a1 * (f1 - (1 + m) * f2 + (1 + m) * f3 - f4);
    double sn = sin(ang), raise = ease(p / .14) - ease((p - (w ? .88 : .90)) / (w ? .12 : .10));
    h = raise * (min(.013, s.lift + .003) + B * (sqrt(sn * sn + .000625) - abs(sn)));
    b[0] = w ? 0 : -ang;
    b[1] = ang;
    lift[0] = w ? 0 : h;
    lift[1] = h;
  } else {
    ang = dir * a * (ease((p - .15) / .2) - ease((p - .56) / .27));
    h = (s.mode == "high" ? min(.015, s.lift + .005) : s.lift) *
        (ease(p / .15) - ease((p - .35) / .11));
    cy = s.lift * (ease((p - .46) / .10) - ease((p - .83) / .12));
    b[0] = b[1] = ang;
    lift[0] = lift[1] = h;
    travel = dir * ((s.E ? L - A : L) * sin(a) + (s.E ? 0 : B * (1 - cos(a))));
  }
  for (int i = 0; i < 2; i++) {
    int j = 6 + 2 * i;
    u[j] = (s.E ? L - A : L) * (cos(b[i]) - 1) + (s.E ? 0 : B * abs(sin(b[i]))) + lift[i] - cy;
    u[j + 1] = b[i];
  }
  return travel;
}
void simulate(Setup s) {
  State d;
  Output out;
  double dt = s.dt;
  d.r = d.r.rotY(s.tilt * deg);
  d.p = {0, 0, s.h0 + B * abs(sin(s.tilt * deg))};
  const double runtime = .4 + s.n * s.T + .55;
  double t = 0, startX = 0, startY = 0;
  bool fail = false;
  FILE *trace = nullptr;
  if (s.number) {
    trace = fopen(("data/" + s.id + ".csv").c_str(), "w");
    if (!trace) {
      perror("Opening simulation trace");
      exit(1);
    }
    fprintf(trace,
            "t,x,y,z,xx,xy,xz,yx,yy,yz,zx,zy,zz,liftL,swingL,liftR,swingR,refL,refSwingL,refR,"
            "refSwingR,forceL,forceC,forceR,TL,SL,TR,SR,tilt,slip,work\n");
  }
  int nt = 0;
  Vec target{};
  const double stall = s.smart ? 3. : 1.0787315,
               freeSpeed = s.smart ? 77 * deg * 6 : deg * 60 / .15;
  const double kp = s.kservo * (s.smart ? 30 : 16), kd = s.kservo * (s.smart ? .19 : .105);
  const double stepCmd = s.smart ? .01 : .02;
  for (int k = 0; k * dt < runtime; k++) {
    t = k * dt;
    if (k == int(round(.4 / dt))) {
      startX = d.p.x;
      startY = d.p.y;
    }
    double ctl = floor((t - s.delay - .4 + 1.e-9) / stepCmd) * stepCmd / s.T;
    out.ref = desired(s, ctl, target) * s.n;
    // Rebuild the mass matrix and generalized forces at the current pose.
    Mat M{};
    Vec F{};
    Rot R = d.r;
    V w{d.v[3], d.v[4], d.v[5]}, gravity{-g * sin(s.slope * deg), 0, -g * cos(s.slope * deg)};
    auto body = [&](const Point &p, const Rot &r, double mass, V size) {
      V diag{mass * (size.y * size.y + size.z * size.z) / 12,
             mass * (size.x * size.x + size.z * size.z) / 12,
             mass * (size.x * size.x + size.y * size.y) / 12};
      auto I = [&](V v) {
        return r.x * (diag.x * v.dot(r.x)) + r.y * (diag.y * v.dot(r.y)) +
               r.z * (diag.z * v.dot(r.z));
      };
      V da{}, vel{}, spin{};
      int j = p.joint;
      if (j >= 0) {
        V u = R.y * (-d.v[j + 1]);
        vel = R.z * d.v[j] + u.cross(p.arm);
        da = u.cross(u.cross(p.arm));
        if (p.spins)
          spin = u;
      }
      V force = (gravity - w.cross(w.cross(p.r)) - w.cross(vel) * 2 - da) * mass;
      V gyro = I(w.cross(spin)) + (w + spin).cross(I(w + spin));
      for (int i = 0; i < N; i++) {
        F[i] += p.lin[i].dot(force) - p.ang[i].dot(gyro);
        V inertia = I(p.ang[i]);
        for (int l = 0; l < N; l++)
          M[i][l] += mass * p.lin[i].dot(p.lin[l]) + inertia.dot(p.ang[l]);
      }
    };
    Point feet[12]{};
    int np = 0;
    Point torso;
    torso.init({}, {}, -1, false, R);
    body(torso, R, s.mass * .54, {.065, .110, H});
    for (int f : {-1, 1})
      for (int side : {-1, 1})
        feet[np++].init(R * V{B * f - s.offset, side * .053, -s.h0}, {}, -1, false, R);
    for (int i = 0; i < 2; i++) {
      int j = 6 + 2 * i;
      double m = s.mass * (.23 + (i == 0 ? s.skew : -s.skew));
      Rot rot = R.rotY(d.q[j + 1]);
      V pivot = R * V{-s.offset, i == 0 ? .0889 : -.0889, L - s.h0 + d.q[j]};
      auto pt = [&](V arm, V extra, bool spin) {
        Point o;
        o.init(pivot + arm + extra, arm, j, spin, R);
        return o;
      };
      double shoe = s.E ? m * .095 : 0;
      body(pt(rot * V{0, 0, (H + (s.E ? .022 : 0)) / 2 - L}, {}, true), rot, m - shoe,
           {.065, .065, H - (s.E ? .022 : 0)});
      V lower = rot * V{0, 0, A - L};
      Rot foot = R.rotY(s.err * deg * (i ? -1 : 1));
      if (s.E)
        body(pt(lower, foot * V{0, 0, .004 - A}, false), foot, shoe, {.072, .061, .008});
      for (int f : {-1, 1})
        for (int side : {-1, 1}) {
          feet[np++] = s.E ? pt(lower, foot * V{.036 * f, .0305 * side, -A}, false)
                           : pt(rot * V{B * f, .031 * side, -L}, {}, true);
        }
    }
    // Map the bounded drive torque to each slide and swing coordinate.
    double tor[4]{};
    for (int j = 6; j < 10; j++) {
      bool lift = j % 2 == 0;
      double q = d.q[j], ratio = lift ? (crank(q + 1.e-6) - crank(q - 1.e-6)) / 2.e-6 : 1;
      double x = lift ? crank(q) : q, goal = lift ? crank(target[j]) : target[j], e = goal - x,
             rate = ratio * d.v[j];
      double error = copysign(max(0., abs(e) - s.lash * deg), e);
      double request = kp * error - kd * rate;
      double limit = stall * s.derate, up = limit * clamp1(1 - rate / freeSpeed),
             lo = -limit * clamp1(1 + rate / freeSpeed);
      double torque = (s.fault >= 0 && t >= .4 + s.fault) ? 0 : clamp(request, lo, up);
      double eta = lift ? .72 : .90;
      F[j] += eta * torque * ratio - (lift ? 5. : .009) * d.v[j];
      // Locally reflected inertia proxy. Constant effective joint inertia.
      M[j][j] += lift ? .19 : .00013;
      int a = j % 2;
      tor[j - 6] = torque;
      if (t >= .4) {
        out.peakT[a] = max(out.peakT[a], abs(torque));
        out.peakV[a] = max(out.peakV[a], abs(rate));
        out.energy += max(0., torque * rate) * dt;
        out.sat += (abs(request - torque) > 1e-6) * dt / 4;
        out.rms[j - 6] += dt * torque * torque;
        if (lift) {
          out.err = max(out.err, abs(target[j] - q));
          out.minq = min(q, out.minq);
          out.maxq = max(q, out.maxq);
        }
      }
    }
    Mat inv = inverse(M);
    add(d.v, mul(inv, F), dt);
    // Up to four corners per pod. Build normal and tangential Jacobians.
    Contact c[12]{};
    int nc = 0;
    double fz[3]{};
    for (int i = 0; i < np; i++) {
      auto &foot = feet[i];
      double gap = d.p.z + foot.r.z;
      out.depth = max(out.depth, -gap);
      if (gap > .0025)
        continue;
      auto &p = c[nc++];
      p.side = i / 4;
      p.J[0] = foot.axis(Z);
      p.J[1] = foot.axis(X);
      p.J[2] = foot.axis(Y);
      for (int l = 0; l < 3; l++) {
        p.P[l] = mul(inv, p.J[l]);
        p.diag[l] = dot(p.J[l], p.P[l]);
      }
      double den = 75 * sqrt(s.kground / 45000) + dt * s.kground;
      p.c = 1 / (dt * den);
      p.bias = gap > 0 ? gap / dt : gap * s.kground / den;
    }
    // Alternate sweep direction and project tangential impulses onto the friction disk.
    for (int it = 0; it < s.iter; it++)
      for (int ic = 0; ic < nc; ic++) {
        auto &p = c[it % 2 ? nc - ic - 1 : ic];
        auto &v = d.v;
        double n =
            max(0., p.l[0] - (dot(p.J[0], v) + p.bias + p.c * p.l[0]) / (p.diag[0] + p.c));
        add(v, p.P[0], n - p.l[0]);
        p.l[0] = n;
        double div = p.diag[1] + p.diag[2];
        double a = p.l[1] - dot(p.J[1], v) / div, b = p.l[2] - dot(p.J[2], v) / div;
        double len = hypot(a, b);
        if (len > s.mu * n) {
          double scale = s.mu * n / len;
          a *= scale;
          b *= scale;
        }
        add(v, p.P[1], a - p.l[1]);
        add(v, p.P[2], b - p.l[2]);
        p.l[1] = a;
        p.l[2] = b;
      }
    double fn = 0, slip = 0;
    for (int i = 0; i < nc; i++) {
      auto &p = c[i];
      double force = p.l[0] / dt;
      fz[p.side] += force;
      fn += force;
      slip += force * hypot(dot(p.J[1], d.v), dot(p.J[2], d.v));
    }
    if (fn > 1 && t >= .4)
      out.slip += slip / fn * dt;
    else if (t > .4)
      out.flight += dt;
    if (t >= .4)
      out.peakForce = max(out.peakForce, fn);
    const double tilt = acos(clamp(d.r.z.z, -1., 1.)) / deg;
    out.peakTilt = max(out.peakTilt, tilt);
    out.peakRoll = max(out.peakRoll, abs(asin(clamp(d.r.y.z, -1., 1.)) / deg));
    assert(isfinite(tilt) && isfinite(d.p.z));
    fail = tilt >= 25 || abs(d.q[6]) > .020 || abs(d.q[8]) > .020 || d.p.z < .05;
    if (trace && (k % max(1, int(round(.01 / dt))) == 0 || fail)) {
      fprintf(trace, "%.6f", t - .4);
      auto num = [&](double v) { fprintf(trace, ",%.8g", v); };
      for (auto v : {d.p, d.r.x, d.r.y, d.r.z}) {
        num(v.x);
        num(v.y);
        num(v.z);
      }
      for (int j = 6; j < 10; j++)
        num(d.q[j]);
      for (int j = 6; j < 10; j++)
        num(target[j]);
      for (double v :
           {fz[1], fz[0], fz[2], tor[0], tor[1], tor[2], tor[3], tilt, out.slip, out.energy})
        num(v);
      fputc('\n', trace);
    }
    nt = k + 1;
    if (fail)
      break;
    d.p = d.p + V{d.v[0], d.v[1], d.v[2]} * dt;
    d.r.advance(V{d.v[3], d.v[4], d.v[5]} * dt);
    for (int j = 6; j < N; j++)
      d.q[j] += dt * d.v[j];
  }
  if (trace)
    fclose(trace);
  double rms = 0;
  for (double e : out.rms)
    rms = max(rms, sqrt(e / max(dt, nt * dt - .4)));
  printf("%s,%d", s.id.c_str(), int(fail));
  for (double a : {t - .4,
                   out.ref * 1000,
                   (d.p.x - startX) * 1000,
                   (d.p.y - startY) * 1000,
                   out.peakTilt,
                   out.peakRoll,
                   atan2(d.r.x.y, d.r.x.x) / deg,
                   out.peakT[0],
                   out.peakT[1],
                   rms,
                   out.peakV[0],
                   out.peakV[1],
                   out.peakForce,
                   out.slip * 1000,
                   out.depth * 1000,
                   out.sat / max(dt, nt * dt - .4),
                   out.energy,
                   out.err * 1000,
                   out.minq * 1000,
                   out.maxq * 1000,
                   out.flight})
    printf(",%.8g", a);
  puts("");
}
int main() {
  puts("id,abort,t_end,goal_mm,x_mm,y_mm,tilt_deg,roll_deg,yaw_deg,lift_Nm,swing_Nm,rms_Nm,"
       "lift_rads,swing_rads,ground_N,slip_mm,penetration_mm,saturated,work_J,tracking_mm,min_"
       "slide_mm,max_slide_mm,flight_s");
  string line;
  while (getline(cin, line)) {
    Setup s{};
    istringstream row(line);
    string extra;
    if (!(row >> s.id >> s.mode >> s.E >> s.smart >> s.n >> s.iter >> s.number >> s.mass >>
          s.mu >> s.angle >> s.lift >> s.T >> s.dt >> s.offset >> s.h0 >> s.skew >> s.derate >>
          s.kground >> s.slope >> s.delay >> s.lash >> s.err >> s.kservo >> s.tilt >>
          s.fault) ||
        (row >> extra)) {
      cerr << "Expected one complete case per line\n";
      return 2;
    }
    // The local batch protocol uses a single identifier as a trace basename.
    if (s.id.size() > 80 ||
        !all_of(
            s.id.begin(), s.id.end(),
            [](unsigned char c) { return isalnum(c) || c == '_' || c == '-' || c == '.'; }) ||
        s.dt < 0.00005 || s.dt > 0.01 || s.n < 1 || s.n > 100 || s.iter < 1 || s.iter > 200 ||
        s.T <= 0 || s.T > 60 || s.mass <= 0 || s.kground <= 0 || s.mu < 0 || s.derate < 0 ||
        s.lash < 0 || abs(s.skew) >= .23) {
      cerr << "Invalid simulation input\n";
      return 2;
    }
    simulate(s);
  }
  return cin.eof() ? 0 : 2;
}
