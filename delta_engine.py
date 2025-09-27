
#a delta engine for now on IO counters, I will add some other stuff later for analysis ig 

# import math
import json

ESP_DELTA = 1e-6

def extract_counters(node, key):
    obj = node
    try:
        for k in key:
            obj = obj[k]
        return obj if obj is not None else 0
    except Exception:
        return 0


def node_deltas(prev_node, curr_node, dt):
    counters = [
            ('io_counters', 'read_bytes'),
            ('io_counters', 'write_bytes'),
            ('read_count',),
            ('write_count',)
    ]
    deltas = {}

    for path in counters:
        prev_val = extract_counters(prev_node, path)
        curr_val = extract_counters(curr_node, path)
        d = curr_val - prev_val

        if d < 0:
            d = curr_val
            restarted = True
        else:
            restarted = False

        key = "_".join(path)
        deltas[key] = d 

    rates = {}
    safe_delta = max(dt, ESP_DELTA)
    rates["read_bps"] = deltas.get('io_counters_read_bytes', 0) / safe_delta
    rates["write_bps"] = deltas.get('io_counters_write_bytes', 0) / safe_delta
    rates["read_ops_s"] = deltas.get('read_count', 0) / safe_delta
    rates["write_ops_s"] = deltas.get('write_count', 0) / safe_delta

    return {"deltas": deltas, "rates": rates}



def delta_engine(prev_snapshot, curr_snapshot):
    curr_ts = curr_snapshot.get("ts")
    prev_ts = prev_snapshot.get("ts") if prev_snapshot else None
    dt = (curr_ts - prev_ts) if prev_ts else None

    prev_map = {}
    if prev_snapshot:
        for n in prev_snapshot.get('nodes', []):
            prev_map[n["id"]] = n 

    curr_map = {}
    augmented_nodes = []
    spawned = 0
    total_read_delta = 0
    total_write_delta = 0
    max_cpu = 0

    for n in curr_snapshot.get('nodes', []):
        node_id = n["id"]
        curr_map[node_id] = n 
        node_entry = dict(n)

        if dt is None or node_id not in prev_map:
            node_entry["is_new"] = True
            node_entry["deltas"] = None
            node_entry["rates"] = None
            spawned += 1 if dt is not None or node_id not in prev_map else 0
        else:
            prev_node = prev_map[node_id]
            node_delta = node_deltas(prev_node, n, dt)

            node_entry["deltas"] = node_delta["deltas"]
            node_entry["rates"] = node_delta["rates"]

            total_write_delta += node_delta["deltas"].get("io_counters_write_bytes", 0)
            total_read_delta += node_delta["deltas"].get("io_counters_read_bytes", 0)

        cpu = n.get("cpu_percent") or 0.0
        if cpu > max_cpu: max_cpu = cpu

        augmented_nodes.append(node_entry)

    terminated = []
    if prev_snapshot:
        for node_id in prev_map:
            if node_id not in curr_map:
                terminated.append(node_id)

    agg = {
            "total_read_bytes": total_read_delta,
            "total_write_bytes": total_write_delta,
            "spaned": spawned,
            "terminated_count": len(terminated),
            "max_cpu": max_cpu,
            "delta": dt
    }

    augmented_snapshot = dict(curr_snapshot)
    augmented_snapshot["nodes"] = augmented_nodes
    augmented_snapshot["analysis"] = { "aggregates": agg, "terminated": terminated }

    return augmented_snapshot, curr_map



