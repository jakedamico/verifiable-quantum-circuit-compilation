#include "vsim.h"

#include <sched.h>

#include <exception>
#include <mutex>

namespace vq {

size_t default_threads() {
    // The CPUs this process may run on, not the machine's: the CPU queue (./q) pins a
    // job to its slot, and a pool wider than the slot would only fight itself.
    cpu_set_t set;
    if (sched_getaffinity(0, sizeof set, &set) == 0 && CPU_COUNT(&set) > 0) return size_t(CPU_COUNT(&set));
    size_t n = std::thread::hardware_concurrency();
    return n ? n : 1;
}

void run_threads(size_t threads, const std::function<void(size_t)> &fn) {
    if (threads <= 1) {
        fn(0);
        return;
    }
    std::vector<std::thread> pool;
    std::exception_ptr error;
    std::mutex mu;
    for (size_t t = 0; t < threads; t++) {
        pool.emplace_back([&, t] {
            try {
                fn(t);
            } catch (...) {
                std::lock_guard<std::mutex> lock(mu);
                if (!error) error = std::current_exception();
            }
        });
    }
    for (auto &th : pool) th.join();
    if (error) std::rethrow_exception(error);
}

}  // namespace vq
