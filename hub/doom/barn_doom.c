// Doom on a computer, played on a Roku. Part of roku-ai-hub; this file is GPL-2.0-or-later, like the Doom engine it is
// linked with (doomgeneric). build.sh downloads and builds it all.
//
// One process = one player. A tiny web server gives the TV the newest picture and reads the remote from the same request:
//   GET /f.jpg?k=<keys held>&p=<keys tapped since the last request>   -> JPEG
//   GET /s?n=<number of the last sound heard>   -> "<number> <sound>:<volume> ..." as soon as there are new ones
// Keys: 1 up, 2 down, 4 left, 8 right, 16 fire, 32 use, 64 next weapon, 128 strafe (with left / right), 256 menu.
// When nobody asks for pictures the game stands still, and after a while the process ends by itself.
//   barn_doom <port> <seconds idle> <jpeg quality> <scale 1|2> [doom arguments, e.g. -iwad freedoom1.wad -warp 1 1]
#include <arpa/inet.h>
#include <netinet/tcp.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
#include "doomgeneric.h"
#include "doomkeys.h"
#include "i_sound.h"
#include "w_wad.h"
#define STB_IMAGE_WRITE_IMPLEMENTATION
#define STBI_WRITE_NO_STDIO
#include "stb_image_write.h"

#define W DOOMGENERIC_RESX
#define H DOOMGENERIC_RESY
extern int key_nextweapon;

static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t fresh = PTHREAD_COND_INITIALIZER;
static uint32_t shown[W * H];
static unsigned frame_no;
static int held, idle_s = 30, quality = 75, scale = 2;
static uint32_t until[9];                    // 0 = not tapped
static uint32_t last_ask, t0;                // t0 moves on while the game is paused

static uint32_t now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint32_t)(t.tv_sec * 1000 + t.tv_nsec / 1000000);
}

void DG_Init(void) { key_nextweapon = 'n'; }
void DG_SetWindowTitle(const char *t) { (void)t; }
void DG_SleepMs(uint32_t ms) { usleep(ms * 1000); }
uint32_t DG_GetTicksMs(void) { return now_ms() - t0; }

void DG_DrawFrame(void) {
    pthread_mutex_lock(&mu);
    memcpy(shown, DG_ScreenBuffer, sizeof shown);
    frame_no++;
    pthread_cond_broadcast(&fresh);
    uint32_t since = now_ms();
    while (now_ms() - last_ask > 1000) {        // nobody is watching: wait, and leave after a while
        if (now_ms() - last_ask > (uint32_t)idle_s * 1000) _exit(0);
        pthread_mutex_unlock(&mu);
        usleep(20000);
        pthread_mutex_lock(&mu);
    }
    t0 += now_ms() - since;
    pthread_mutex_unlock(&mu);
}

// The remote's keys as Doom keys. Going forward also runs after a moment and keeps trying doors and switches, so one
// thumb is enough; fire also says "use", which restarts the level after dying.
enum { UP, DOWN, LEFT, RIGHT, FIRE, USE, RUN, NEXTW, SLEFT, SRIGHT, MENU, ENTER, NKEYS };
static const unsigned char code[NKEYS] = {KEY_UPARROW, KEY_DOWNARROW, KEY_LEFTARROW, KEY_RIGHTARROW, KEY_FIRE, KEY_USE,
                                          KEY_RSHIFT, 'n', KEY_STRAFE_L, KEY_STRAFE_R, KEY_ESCAPE, KEY_ENTER};
int DG_GetKey(int *pressed, unsigned char *key) {
    static int down[NKEYS];
    static uint32_t up_since;
    int want[NKEYS] = {0};
    uint32_t t = now_ms();
    pthread_mutex_lock(&mu);
    int k = now_ms() - last_ask > 1000 ? 0 : held;
    for (int i = 0; i < 9; i++)
        if (until[i]) {                          // a tap counts for a moment, even if the finger is already gone
            if ((int32_t)(until[i] - t) > 0) k |= 1 << i;
            else until[i] = 0;
        }
    pthread_mutex_unlock(&mu);
    want[UP] = k & 1; want[DOWN] = !!(k & 2);
    int side = !!(k & 128);
    want[LEFT] = (k & 4) && !side; want[RIGHT] = (k & 8) && !side;
    want[SLEFT] = (k & 4) && side; want[SRIGHT] = (k & 8) && side;
    want[FIRE] = want[ENTER] = !!(k & 16); want[NEXTW] = !!(k & 64); want[MENU] = !!(k & 256);
    if (!want[UP]) up_since = t;
    want[RUN] = want[UP] && t - up_since > 350;
    want[USE] = !!(k & 32) || ((want[UP] || want[FIRE]) && t % 400 < 90);
    for (int i = 0; i < NKEYS; i++)
        if (want[i] != down[i]) {
            down[i] = want[i];
            *pressed = want[i];
            *key = code[i];
            return 1;
        }
    return 0;
}

// ---- sounds: only their names go to the TV, which plays them itself
#define NOISES 64
static struct { char name[9]; int vol; } noise[NOISES];
static unsigned noises;
static uint32_t busy[64];

static boolean snd_init(boolean prefix) { (void)prefix; return true; }
static void snd_none(void) {}
static int snd_lump(sfxinfo_t *s) {
    char n[12];
    snprintf(n, sizeof n, "ds%s", s->link ? s->link->name : s->name);
    return W_GetNumForName(n);
}
static void snd_params(int c, int vol, int sep) { (void)c; (void)vol; (void)sep; }
static int snd_start(sfxinfo_t *s, int c, int vol, int sep) {
    (void)sep;
    if (c < 0 || c >= 64) return -1;
    pthread_mutex_lock(&mu);
    snprintf(noise[noises % NOISES].name, 9, "%s", s->link ? s->link->name : s->name);
    noise[noises % NOISES].vol = vol;
    noises++;
    busy[c] = now_ms() + W_LumpLength(s->lumpnum) / 11;
    pthread_cond_broadcast(&fresh);
    pthread_mutex_unlock(&mu);
    return c;
}
static void snd_stop(int c) { if (c >= 0 && c < 64) busy[c] = 0; }
static boolean snd_playing(int c) { return c >= 0 && c < 64 && busy[c] && (int32_t)(busy[c] - now_ms()) > 0; }
static void snd_cache(sfxinfo_t *s, int n) { (void)s; (void)n; }
static snddevice_t devices[] = {SNDDEVICE_SB};
sound_module_t DG_sound_module = {devices, 1, snd_init, snd_none, snd_lump, snd_none, snd_params, snd_start, snd_stop, snd_playing, snd_cache};
int use_libsamplerate = 0;
float libsamplerate_scale = 0.65f;

struct out { unsigned char *b; int n, cap; };
static void put(void *c, void *data, int n) {
    struct out *o = c;
    if (o->n + n > o->cap) o->b = realloc(o->b, o->cap = (o->n + n) * 2);
    memcpy(o->b + o->n, data, n);
    o->n += n;
}

static int number(const char *q, const char *name) {
    const char *p = strstr(q, name);
    return p ? atoi(p + strlen(name)) : 0;
}

static void *serve(void *arg) {
    int fd = (int)(long)arg, one = 1;
    static __thread uint32_t copy[W * H];
    unsigned char *rgb = malloc(W * H * 3);
    struct out o = {0};
    static unsigned seen;                   // shared: two requests at once get two different pictures
    char req[2048];
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one);
    struct timeval tv = {15, 0};
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    int have = 0;
    for (;;) {
        char *end;
        req[have] = 0;
        while (!(end = strstr(req, "\r\n\r\n"))) {
            int n = have < (int)sizeof req - 1 ? recv(fd, req + have, sizeof req - 1 - have, 0) : 0;
            if (n <= 0) goto done;
            have += n;
            req[have] = 0;
        }
        *end = 0;
        int close_it = strstr(req, "onnection: close") != NULL;
        char *eol = strstr(req, "\r\n");
        if (eol) *eol = 0;
        if (!strncmp(req, "GET /s?", 7)) {
            char text[1400], head[160];
            int last = number(req, "n="), n;
            struct timespec w;
            clock_gettime(CLOCK_REALTIME, &w);
            w.tv_sec += 4;
            pthread_mutex_lock(&mu);
            while (last >= 0 && noises <= (unsigned)last && !pthread_cond_timedwait(&fresh, &mu, &w)) {}
            n = snprintf(text, sizeof text, "%u", noises);
            unsigned from = last < 0 ? noises : (unsigned)last;
            if (from > noises) from = noises;
            if (noises - from > 12) from = noises - 12;
            for (; from < noises; from++)
                n += snprintf(text + n, sizeof text - n, " %s:%d", noise[from % NOISES].name, noise[from % NOISES].vol);
            pthread_mutex_unlock(&mu);
            int hn = snprintf(head, sizeof head, "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\nConnection: %s\r\n\r\n",
                              n, close_it ? "close" : "keep-alive");
            if (send(fd, head, hn, MSG_NOSIGNAL | MSG_MORE) < 0 || send(fd, text, n, MSG_NOSIGNAL) < 0 || close_it) goto done;
            int used = end + 4 - req;
            memmove(req, req + used, have -= used);
            continue;
        }
        if (strncmp(req, "GET /f.jpg", 10)) {
            const char *no = "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";
            send(fd, no, strlen(no), MSG_NOSIGNAL);
            goto done;
        }
        int k = number(req, "k="), p = number(req, "p=");
        pthread_mutex_lock(&mu);
        last_ask = now_ms();
        held = k;
        for (int i = 0; i < 9; i++)
            if (p & (1 << i)) until[i] = (now_ms() + 130) | 1;
        struct timespec w;
        clock_gettime(CLOCK_REALTIME, &w);
        w.tv_nsec += 80000000;
        if (w.tv_nsec >= 1000000000) { w.tv_sec++; w.tv_nsec -= 1000000000; }
        while (frame_no == seen && !pthread_cond_timedwait(&fresh, &mu, &w)) {}
        seen = frame_no;
        memcpy(copy, shown, sizeof copy);
        pthread_mutex_unlock(&mu);
        // Doom draws 320 x 200 doubled to 640 x 400; scale 1 sends every other pixel: a quarter of the work for the TV
        int step = scale == 1 ? 2 : 1, n = 0;
        for (int y = 0; y < H; y += step)
            for (int x = 0; x < W; x += step) {
                uint32_t v = copy[y * W + x];
                rgb[n++] = v >> 16; rgb[n++] = v >> 8; rgb[n++] = v;
            }
        o.n = 0;
        stbi_write_jpg_to_func(put, &o, W / step, H / step, 3, rgb, quality);
        char head[200];
        int hn = snprintf(head, sizeof head, "HTTP/1.1 200 OK\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n"
                          "Cache-Control: no-store\r\nConnection: %s\r\n\r\n", o.n, close_it ? "close" : "keep-alive");
        if (send(fd, head, hn, MSG_NOSIGNAL | MSG_MORE) < 0 || send(fd, o.b, o.n, MSG_NOSIGNAL) < 0 || close_it) goto done;
        int used = end + 4 - req;
        memmove(req, req + used, have -= used);
    }
done:
    close(fd);
    free(rgb);
    free(o.b);
    return NULL;
}

static void *listener(void *arg) {
    int s = *(int *)arg;
    for (;;) {
        int fd = accept(s, NULL, NULL);
        pthread_t t;
        if (fd >= 0 && !pthread_create(&t, NULL, serve, (void *)(long)fd)) pthread_detach(t);
        else if (fd >= 0) close(fd);
    }
}

int main(int argc, char **argv) {
    if (argc < 5) return fprintf(stderr, "usage: barn_doom port idle quality scale [doom arguments]\n"), 2;
    signal(SIGPIPE, SIG_IGN);
    idle_s = atoi(argv[2]); quality = atoi(argv[3]); scale = atoi(argv[4]);
    int s = socket(AF_INET, SOCK_STREAM, 0), one = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(atoi(argv[1])), .sin_addr.s_addr = htonl(INADDR_ANY)};
    if (bind(s, (void *)&a, sizeof a) || listen(s, 16)) return perror("port"), 1;
    t0 = now_ms();
    last_ask = now_ms();
    pthread_t t;
    pthread_create(&t, NULL, listener, &s);
    argv[4] = argv[0];
    doomgeneric_Create(argc - 4, argv + 4);
    for (;;) doomgeneric_Tick();
}
