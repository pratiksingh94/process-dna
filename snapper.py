import io
import psutil
import os
import time
import json
import signal
import sys

# from storage import write_snapshot


"""
deciding on a fixed schema, this is notes for myself

{
    ts,
    root id,
    root: {} metadata of root
    nodes: [{
        pid
        ppid
        all other stuff
    }]
}

"""



def get_process(pid=None, name=None):
    if pid:
        try:
            return psutil.Process(pid)
        except psutil.NoSuchProcess:
            print(f"No process with PID {pid} found")
            sys.exit(1)
    elif name:
        for p in psutil.process_iter(['name']):
            if p.info["name"] == name:
                return p
        print(f"No process with name '{name}' found")
        sys.exit(1)
    else:
        print("Must provide --pid or --name")
        sys.exit(1)


def list_proc_fds(pid):
    res = []
    fd_dir = f"/proc/{pid}/fd"

    try:
        for fd in os.listdir(fd_dir):
            try:
                target = os.readlink(os.path.join(fd_dir, fd))
                res.append(target)
            except Exception:
                continue
    except Exception:
        pass

    return res



def get_all_nodes(root_proc: psutil.Process, max_depth=None):
    nodes = []
    def _get_nodes(p: psutil.Process, depth):
        try:
            pid = p.pid
            create_time = p.create_time()
            node_id = f"{pid}@{int(create_time)}"

            try:
                open_files = [f.path for f in p.open_files()]
            except Exception:
                open_files = []

            proc_fd_targets = list_proc_fds(pid)
            open_files_combined = list(dict.fromkeys(open_files + proc_fd_targets))

            node = {
                    "id": node_id,
                    "pid": pid,
                    "ppid": p.ppid(),
                    "create_time": create_time,
                    "name": p.name(),
                    "cmdline": p.cmdline(),
                    "uid": p.uids().real if hasattr(p, "uids") else None,
                    "open_files": open_files_combined,
                    "io_counters": (p.io_counters()._asdict() if p.io_counters() else {}),
                    "status": p.status(),
                    "threads": len(p.threads()),
                    "depth": depth
            }
            nodes.append(node)

            if max_depth is None or depth+1 <= max_depth:
                for c in p.children():
                    _get_nodes(c, depth+1)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    _get_nodes(root_proc, 0)
    return nodes




def build_snapshot(p: psutil.Process):
    try:
        nodes = get_all_nodes(p)
        root_id = f"{p.pid}@{int(p.create_time())}"
        root_node = None

        for i, n in enumerate(nodes):
            if n.get("id") == root_id:
                root_node = n
                del nodes[i]
                break

        if root_node is None:
            root_node = {
                    "id": root_id,
                    "pid": p.pid,
                    "create_time": p.create_time(),
                    "name": p.name(),
                    "cmdline": p.cmdline(),
                    "uid": p.uids().real if hasattr(p, "uids") else None,
                    "open_files": list_proc_fds(p.pid),
                    "io_counters": (p.io_counters()._asdict() if p.io_counters() else {}),
                    "status": p.status(),
                    "threads": len(p.threads()),
                    "depth": 0
            }

        return {
                "ts": time.time(),
                "root_id": root_id,
                "root": root_node,
                "nodes": nodes
        }
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None



def start_snapshot_collection(pid, name, destination, interval, duration):
    proc = get_process(pid, name)
    if destination is None:
        destination = f"/tmp/ProcessDNA-{proc.pid}-{proc.name()}.jsonl"
    print(f"Collecting snapshots for PID {proc.pid} ({proc.name()}) in file {destination}")

    snapshot_count = 0
    with open(destination, "a") as f:
        proc.cpu_percent(interval=None) # doing it once so it doesnt return 0.0 everytime
        while True:
            snapshot = build_snapshot(proc)
            if snapshot:
                f.write(json.dumps(snapshot) + '\n')
                snapshot_count += 1
            else:
                break
            time.sleep(interval)

    print(f"{snapshot_count} snapshots saved")



