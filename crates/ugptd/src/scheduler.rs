use std::cmp::Ordering;
use std::collections::BinaryHeap;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering as AtomOrd};
use std::sync::{Arc, Mutex};
use std::time::Instant;
use tokio::sync::Notify;

#[derive(Debug, Eq, PartialEq)]
struct Waiter {
    /// Lower number = higher priority: 0=P0 interactive guide/watchdog, 1=P1 user agent, 2=P2 delegated sub-agent
    priority: u8,
    seq: u64,
    id: u64,
}

impl Ord for Waiter {
    fn cmp(&self, other: &Self) -> Ordering {
        // BinaryHeap is max-heap -> invert priority and seq so P0 + oldest wins first!
        other
            .priority
            .cmp(&self.priority)
            .then_with(|| other.seq.cmp(&self.seq))
    }
}

impl PartialOrd for Waiter {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

struct Inner {
    max_slots: usize,
    busy_slots: usize,
    next_seq: u64,
    queue: BinaryHeap<Waiter>,
}

/// Priority Fair KV-Slot Scheduler for shared SLM continuous batching.
/// Ensures P0 interactive error guides preempt P2 background frontier sub-agents,
/// and supports I/O-aware slot yielding (drop SlotPermit before running shell/OS I/O!).
#[derive(Clone)]
pub struct SlotScheduler {
    inner: Arc<Mutex<Inner>>,
    notify: Arc<Notify>,
    busy_metric: Arc<AtomicUsize>,
    p0_total: Arc<AtomicU64>,
    p1_total: Arc<AtomicU64>,
    p2_total: Arc<AtomicU64>,
}

pub struct SlotPermit {
    scheduler: SlotScheduler,
    pub wait_ms: f64,
}

impl Drop for SlotPermit {
    fn drop(&mut self) {
        let mut g = self.scheduler.inner.lock().unwrap();
        g.busy_slots = g.busy_slots.saturating_sub(1);
        self.scheduler.busy_metric.store(g.busy_slots, AtomOrd::Relaxed);
        drop(g);
        self.scheduler.notify.notify_waiters();
    }
}

impl SlotScheduler {
    pub fn new(max_slots: usize) -> Self {
        Self {
            inner: Arc::new(Mutex::new(Inner {
                max_slots: max_slots.max(1),
                busy_slots: 0,
                next_seq: 0,
                queue: BinaryHeap::new(),
            })),
            notify: Arc::new(Notify::new()),
            busy_metric: Arc::new(AtomicUsize::new(0)),
            p0_total: Arc::new(AtomicU64::new(0)),
            p1_total: Arc::new(AtomicU64::new(0)),
            p2_total: Arc::new(AtomicU64::new(0)),
        }
    }

    pub fn max_slots(&self) -> usize {
        self.inner.lock().unwrap().max_slots
    }

    pub fn busy_slots(&self) -> usize {
        self.busy_metric.load(AtomOrd::Relaxed)
    }

    pub fn counts(&self) -> (u64, u64, u64) {
        (
            self.p0_total.load(AtomOrd::Relaxed),
            self.p1_total.load(AtomOrd::Relaxed),
            self.p2_total.load(AtomOrd::Relaxed),
        )
    }

    pub async fn acquire(&self, priority: u8) -> SlotPermit {
        match priority {
            0 => {
                self.p0_total.fetch_add(1, AtomOrd::Relaxed);
            }
            1 => {
                self.p1_total.fetch_add(1, AtomOrd::Relaxed);
            }
            _ => {
                self.p2_total.fetch_add(1, AtomOrd::Relaxed);
            }
        }
        let t0 = Instant::now();
        let my_id = {
            let mut g = self.inner.lock().unwrap();
            if g.busy_slots < g.max_slots && g.queue.is_empty() {
                g.busy_slots += 1;
                self.busy_metric.store(g.busy_slots, AtomOrd::Relaxed);
                return SlotPermit {
                    scheduler: self.clone(),
                    wait_ms: 0.0,
                };
            }
            g.next_seq += 1;
            let seq = g.next_seq;
            g.queue.push(Waiter {
                priority,
                seq,
                id: seq,
            });
            seq
        };

        loop {
            let notified = self.notify.notified();
            {
                let mut g = self.inner.lock().unwrap();
                if g.busy_slots < g.max_slots {
                    if let Some(top) = g.queue.peek() {
                        if top.id == my_id {
                            g.queue.pop();
                            g.busy_slots += 1;
                            self.busy_metric.store(g.busy_slots, AtomOrd::Relaxed);
                            return SlotPermit {
                                scheduler: self.clone(),
                                wait_ms: t0.elapsed().as_secs_f64() * 1000.0,
                            };
                        }
                    }
                }
            }
            notified.await;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_priority_preemption_p0_over_p2() {
        let sched = SlotScheduler::new(1);
        let hold = sched.acquire(1).await;
        let s2 = sched.clone();
        let t_p2 = tokio::spawn(async move {
            let _p = s2.acquire(2).await;
            2u8
        });
        tokio::task::yield_now().await;
        let s0 = sched.clone();
        let t_p0 = tokio::spawn(async move {
            let _p = s0.acquire(0).await;
            0u8
        });
        tokio::task::yield_now().await;
        drop(hold);
        assert_eq!(t_p0.await.unwrap(), 0);
        assert_eq!(t_p2.await.unwrap(), 2);
    }
}

