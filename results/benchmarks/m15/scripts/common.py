import os, resource, time, json
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
def rss_children(): return resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0
def cgpeak():
    try:
        p = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().strip().split("::")[1]
        return int(open(p + "/memory.peak").read()) / 1048576.0
    except Exception:
        return None
class Timer:
    def __init__(self): self.T = {}
    def __call__(self, name, f, reps=1):
        r = None
        for _ in range(reps):
            t = time.perf_counter(); r = f(); self.T.setdefault(name, []).append(time.perf_counter() - t)
        return r
def finish(task, T, OUT):
    OUT.update(rss_mb=rss(), rss_children_mb=rss_children(), cgroup_peak_mb=cgpeak(), load_start=os.environ.get("LOAD_START", ""))
    print("RESULT " + json.dumps({"task": task, "times": T, "out": OUT}, default=str), flush=True)
