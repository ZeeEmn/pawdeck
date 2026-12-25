import sys, time, random
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server
ev = []; server.send_mouse = lambda f, dx=0, dy=0, data=0: ev.append((time.perf_counter(), f, dx, dy, data))
random.seed(1); t0 = time.perf_counter()
for i in range(120):
    server.handle({"type":"move","dx":12.8,"dy":-3.3}); time.sleep(random.choice([.008,.016,.016,.026]))
server.handle({"type":"click","button":"left"}); time.sleep(.2)
m = [e for e in ev if e[1] == 1]; span = m[-1][0]-m[0][0]
print("updates/s in", round(120/span), "cursor moves/s out", round(len(m)/span), "biggest jump", max(abs(e[2]) for e in m))
print("total", sum(e[2] for e in m), sum(e[3] for e in m), "expected", 1536, -396)
k = next(i for i,e in enumerate(ev) if e[1] == 2); print("moves after click", sum(e[1]==1 for e in ev[k:]))
assert (sum(e[2] for e in m), sum(e[3] for e in m)) == (1536, -396) and len(m) / span > 100 and max(abs(e[2]) for e in m) <= 13 and not sum(e[1] == 1 for e in ev[k:])
print("PASS")
