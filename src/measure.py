# for recording how long each step takes and how much memory it uses.
import os
import time
import resource    


def peak_memory_mb():
    # max amount of memory used in Mb so far
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / 1024          # Linux gives Kb


def measure(step, t0):
    # print how long a step took since t0 and memory so far
    seconds = time.time() - t0
    memory = peak_memory_mb()
    print(step, ":", round(seconds, 1), "s,", round(memory), "MB peak")
    return seconds


def folder_size_mb(path):
    # total size of all files in a folder 
    total = 0
    for folder, subfolders, files in os.walk(path):
        for f in files:
            total = total + os.path.getsize(os.path.join(folder, f))
    return total / 1e6