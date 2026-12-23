// Test helper only (never shipped): lets the Bedrock server start without IPv6 and
// runs its clock RDP_SPEED times faster, so that long tests finish sooner.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

#define REAL(ret, name, ...) static ret (*r_##name)(__VA_ARGS__); if (!r_##name) r_##name = dlsym(RTLD_NEXT, #name)

static double speed = 0;
static struct timespec base_mono, base_real;
static int (*real_clock)(clockid_t, struct timespec *);

static void init(void) {
  if (speed > 0) return;
  real_clock = dlsym(RTLD_NEXT, "clock_gettime");
  real_clock(CLOCK_MONOTONIC, &base_mono);
  real_clock(CLOCK_REALTIME, &base_real);
  const char *s = getenv("RDP_SPEED");
  double v = s ? atof(s) : 1;
  speed = v >= 1 ? v : 1;
}
__attribute__((constructor)) static void start(void) { init(); }

static inline int64_t ns(const struct timespec *t) { return (int64_t)t->tv_sec * 1000000000LL + t->tv_nsec; }
static inline struct timespec ts(int64_t n) { struct timespec t; if (n < 0) n = 0; t.tv_sec = n / 1000000000LL; t.tv_nsec = n % 1000000000LL; return t; }
static inline int is_real(clockid_t c) { return c == CLOCK_REALTIME || c == CLOCK_REALTIME_COARSE; }
static inline int is_mono(clockid_t c) { return c == CLOCK_MONOTONIC || c == CLOCK_MONOTONIC_RAW || c == CLOCK_MONOTONIC_COARSE || c == CLOCK_BOOTTIME; }

static struct timespec warp(clockid_t c, struct timespec t) {
  const struct timespec *b = is_real(c) ? &base_real : &base_mono;
  return ts(ns(b) + (int64_t)((ns(&t) - ns(b)) * speed));
}
static struct timespec unwarp(clockid_t c, struct timespec t) {
  const struct timespec *b = is_real(c) ? &base_real : &base_mono;
  int64_t d = ns(&t) - ns(b);
  if (d > 4000000000000000LL) return t; // "forever"
  return ts(ns(b) + (int64_t)(d / speed));
}

int clock_gettime(clockid_t c, struct timespec *t) {
  init();
  int r = real_clock(c, t);
  if (r == 0 && speed > 1 && (is_real(c) || is_mono(c))) *t = warp(c, *t);
  return r;
}
int gettimeofday(struct timeval *restrict tv, void *restrict tz) {
  struct timespec t; (void)tz;
  clock_gettime(CLOCK_REALTIME, &t);
  tv->tv_sec = t.tv_sec; tv->tv_usec = t.tv_nsec / 1000;
  return 0;
}
int nanosleep(const struct timespec *a, struct timespec *b) {
  REAL(int, nanosleep, const struct timespec *, struct timespec *); init();
  struct timespec t = ts((int64_t)(ns(a) / speed));
  return r_nanosleep(&t, b);
}
int clock_nanosleep(clockid_t c, int f, const struct timespec *a, struct timespec *b) {
  REAL(int, clock_nanosleep, clockid_t, int, const struct timespec *, struct timespec *); init();
  struct timespec t = (f & TIMER_ABSTIME) ? unwarp(c, *a) : ts((int64_t)(ns(a) / speed));
  return r_clock_nanosleep(c, f, &t, b);
}
int usleep(useconds_t u) { struct timespec t = ts((int64_t)u * 1000); return nanosleep(&t, NULL); }
int pthread_cond_timedwait(pthread_cond_t *restrict c, pthread_mutex_t *restrict m, const struct timespec *restrict a) {
  REAL(int, pthread_cond_timedwait, pthread_cond_t *, pthread_mutex_t *, const struct timespec *); init();
  // The absolute time may be on either clock; pick the one it is closer to.
  int64_t n = ns(a), dr = llabs(n - ns(&base_real)), dm = llabs(n - ns(&base_mono));
  struct timespec t = unwarp(dr < dm ? CLOCK_REALTIME : CLOCK_MONOTONIC, *a);
  return r_pthread_cond_timedwait(c, m, &t);
}
int pthread_cond_clockwait(pthread_cond_t *c, pthread_mutex_t *m, clockid_t k, const struct timespec *a) {
  REAL(int, pthread_cond_clockwait, pthread_cond_t *, pthread_mutex_t *, clockid_t, const struct timespec *); init();
  struct timespec t = unwarp(k, *a);
  return r_pthread_cond_clockwait(c, m, k, &t);
}
int poll(struct pollfd *f, nfds_t n, int ms) {
  REAL(int, poll, struct pollfd *, nfds_t, int); init();
  return r_poll(f, n, ms > 0 ? (int)(ms / speed) + 1 : ms);
}
int epoll_wait(int e, struct epoll_event *v, int n, int ms) {
  REAL(int, epoll_wait, int, struct epoll_event *, int, int); init();
  return r_epoll_wait(e, v, n, ms > 0 ? (int)(ms / speed) + 1 : ms);
}

// ---- no IPv6 in the sandbox: pretend with a loopback IPv4 socket ----
static unsigned char mapped[65536];
#define MAPPED(fd) ((fd) >= 0 && (fd) < 65536 && mapped[fd])
int socket(int d, int t, int p) {
  REAL(int, socket, int, int, int);
  int six = d == AF_INET6, fd = r_socket(six ? AF_INET : d, t, p);
  if (fd >= 0 && fd < 65536) mapped[fd] = six;
  return fd;
}
int bind(int fd, const struct sockaddr *a, socklen_t l) {
  REAL(int, bind, int, const struct sockaddr *, socklen_t);
  if (!MAPPED(fd) || !a || a->sa_family != AF_INET6) return r_bind(fd, a, l);
  struct sockaddr_in s; memset(&s, 0, sizeof s);
  s.sin_family = AF_INET; s.sin_port = ((const struct sockaddr_in6 *)a)->sin6_port; s.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  return r_bind(fd, (struct sockaddr *)&s, sizeof s);
}
int setsockopt(int fd, int lv, int o, const void *v, socklen_t l) {
  REAL(int, setsockopt, int, int, int, const void *, socklen_t);
  return MAPPED(fd) && lv == IPPROTO_IPV6 ? 0 : r_setsockopt(fd, lv, o, v, l);
}
int getsockname(int fd, struct sockaddr *a, socklen_t *l) {
  REAL(int, getsockname, int, struct sockaddr *, socklen_t *);
  if (!MAPPED(fd) || !a || *l < sizeof(struct sockaddr_in6)) return r_getsockname(fd, a, l);
  struct sockaddr_in s; socklen_t n = sizeof s;
  int r = r_getsockname(fd, (struct sockaddr *)&s, &n);
  if (r) return r;
  struct sockaddr_in6 *o = (struct sockaddr_in6 *)a; memset(o, 0, sizeof *o);
  o->sin6_family = AF_INET6; o->sin6_port = s.sin_port; o->sin6_addr = in6addr_loopback; *l = sizeof *o;
  return 0;
}
ssize_t sendto(int fd, const void *b, size_t n, int f, const struct sockaddr *a, socklen_t l) {
  REAL(ssize_t, sendto, int, const void *, size_t, int, const struct sockaddr *, socklen_t);
  return MAPPED(fd) && a && a->sa_family == AF_INET6 ? (ssize_t)n : r_sendto(fd, b, n, f, a, l);
}
