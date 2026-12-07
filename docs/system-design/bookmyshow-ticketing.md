# High-scale ticket booking system: BookMyShow-style design

## 1. Problem statement and assumptions

Design a ticket-booking platform for a very high-demand concert or sporting event. The system must handle a sudden burst of millions of users while preserving fair access, inventory correctness, payment reliability, and availability.

Illustrative assumptions (not actual BookMyShow traffic):

| Parameter | Assumption |
|---|---:|
| Users in waiting room | 5 million |
| Available tickets | 100,000 |
| Peak arrival window | 10 minutes |
| Example sale duration | 12 minutes |
| Inventory | 100,000 tickets |

Clarify business rules: assigned seats versus general admission, queue eligibility window, presale/priority groups, maximum tickets per account, reservation duration, payment-provider limits, and refund/late-payment policy.

## 2. Functional and non-functional requirements

### Functional

- Discover events and view event/venue information.
- Join a virtual waiting room.
- Receive a persistent queue position and admission token.
- Select seats or ticket categories after admission.
- Temporarily reserve inventory.
- Complete payment within a defined time.
- Confirm booking and issue tickets.
- Release expired or failed reservations.
- Notify users and support reconciliation.

### Non-functional

- Scale queue/status traffic to millions of users.
- Maintain high availability during a sale.
- Provide transparent, auditable admission fairness.
- Never oversell confirmed inventory.
- Protect against bots, replay, and token manipulation.
- Bound booking and payment load.
- Recover safely from Redis, database, payment, node, and AZ failures.

Prioritise inventory correctness and controlled admission over unrestricted access to booking APIs.

## 3. High-level architecture

~~~mermaid
flowchart TD
    U[Millions of users] --> CF[CloudFront]
    CF --> WAF[AWS WAF / bot controls]
    WAF --> EDGE[API Gateway / ALB]
    EDGE --> WR[Virtual waiting room]

    WR --> R[(Redis queue state)]
    WR --> LOG[(Durable queue event log)]
    WR --> ADM[Admission controller]
    ADM --> TOKEN[Signed admission token]

    TOKEN --> BOOK[Booking API]
    BOOK --> INV[Inventory service]
    INV --> DB[(Transactional inventory DB)]

    BOOK --> PAY[Payment service]
    PAY --> PG[Payment gateway]
    PG --> CB[Verified payment callback]
    CB --> BOOK

    BOOK --> BUS[Kafka / SQS]
    BUS --> TICKET[Ticket generation]
    BUS --> NOTIFY[Notifications]
    BUS --> ANALYTICS[Analytics]
~~~

Separate two traffic planes:

**Waiting-room plane**
- Handles lightweight queue joins and status polling.
- Manages queue positions, eligibility, and admission tokens.
- Must not overwhelm transactional services.

**Booking plane**
- Receives only admitted users.
- Performs inventory reservation, payment orchestration, and confirmation.
- Scales independently from waiting-room traffic.

## 4. Fair admission: who gets the opportunity first?

No queue algorithm is universally fair. The policy must be explicit, published, abuse-resistant, and auditable.

### Options

| Strategy | Behavior | Trade-off |
|---|---|---|
| Strict FIFO | Earlier arrival gets earlier position | Sensitive to network timing, bots, and race conditions |
| Randomised lottery | Eligible users in a defined window are randomly ordered | Equal opportunity within the eligibility window, not arrival-order fairness |
| Hybrid | Randomise initial eligible cohort; append later arrivals FIFO | Balances fairness and late-arrival handling |

### Recommended policy: hybrid virtual waiting room

1. Open the waiting room before the sale.
2. Accept eligible users during the published pre-sale window.
3. At sale opening, freeze the eligible cohort and assign random queue positions.
4. Persist the assignment and an audit record.
5. Append arrivals after the cutoff at the tail in FIFO order.
6. Admit users gradually according to measured booking/payment capacity.
7. Preserve queue identity on reconnect; do not issue a new position for a transient disconnect.

The policy must define how accounts, presale eligibility, accessibility needs, and purchase limits are handled. Randomisation should be auditable and protected against operator manipulation.

### Queue workflow

~~~mermaid
sequenceDiagram
    participant U as User
    participant W as Waiting room
    participant R as Redis
    participant L as Durable log
    participant A as Admission controller
    participant B as Booking API

    U->>W: Join waiting room
    W->>W: Validate identity and abuse signals
    W->>R: Create queue entry
    W->>L: Persist queue event

    Note over A: Sale cutoff
    A->>L: Read eligible cohort
    A->>A: Randomise and persist positions
    A->>R: Publish queue state

    A->>U: Issue signed admission token
    U->>B: Start booking
    B->>B: Validate token server-side
    B-->>U: Permit booking
~~~

### Admission token

Illustrative claims:

~~~json
{
  "event_id": "concert-2027",
  "queue_id": "queue-123456",
  "position": 1532,
  "issued_at": 1800000000,
  "expires_at": 1800000600,
  "nonce": "unique-random-value"
}
~~~

Sign tokens cryptographically. Validate event, expiry, signature, nonce/replay policy, and queue admission status on the server. Never trust a client-supplied position.

Controls:
- Verified identity and eligibility checks.
- One queue entry per defined identity policy.
- Device/session abuse signals and bot challenges.
- Rate limits and purchase limits.
- Signed, short-lived, server-validated tokens.
- Reconnection preserves an existing queue entry.
- Do not rely on IP address alone; legitimate users share NAT and carrier IPs.

Queue admission order is not a guarantee of a specific seat. It gives the user an opportunity to choose from remaining inventory.

## 5. Admission control and backpressure

The admission controller should use measured capacity rather than ticket count alone.

Inputs:
- Active booking sessions.
- Booking API p95/p99 latency and error rate.
- PostgreSQL CPU/DB load, connection utilisation, and transaction latency.
- Payment provider request quotas and latency.
- Inventory reservation throughput.
- Queue depth and downstream saturation.

If PostgreSQL reaches 95% CPU and booking latency rises sharply, reduce or pause admissions even if tickets remain. Diagnose the bottleneck and resume gradually after health gates pass.

Do not automatically scale booking Pods without checking database connection multiplication and downstream capacity.

## 6. Inventory correctness and double-booking prevention

The transactional inventory database is the source of truth. Redis can cache read-only availability but must not independently decide seat ownership.

### Seat lifecycle

~~~mermaid
stateDiagram-v2
    [*] --> AVAILABLE
    AVAILABLE --> HELD: Atomic reservation
    HELD --> BOOKED: Payment confirmed
    HELD --> AVAILABLE: Expiry or confirmed failure
    BOOKED --> [*]
~~~

### Example schema

~~~sql
CREATE TABLE seats (
    event_id VARCHAR(100),
    seat_id VARCHAR(50),
    status VARCHAR(20),
    reservation_id UUID,
    hold_expires_at TIMESTAMP,
    PRIMARY KEY (event_id, seat_id)
);
~~~

### Atomic conditional reservation

~~~sql
UPDATE seats
SET
    status = 'HELD',
    reservation_id = :reservation_id,
    hold_expires_at = NOW() + INTERVAL '5 minutes'
WHERE
    event_id = :event_id
    AND seat_id = :seat_id
    AND status = 'AVAILABLE'
RETURNING seat_id;
~~~

- One returned row means the reservation succeeded.
- Zero returned rows means the seat is no longer available.
- Commit before telling the user the hold succeeded.
- Keep the transaction short.
- Release expired holds only when reservation ownership and expiry still match, preventing stale cleanup from releasing a newer hold.

For general-admission inventory, use a transactional counter/ledger with constraints so successful reservations cannot exceed sellable capacity.

## 7. Payment workflow: Saga, idempotency, reconciliation

Never keep a database transaction open while waiting for an external payment gateway.

~~~mermaid
sequenceDiagram
    participant U as User
    participant B as Booking service
    participant I as Inventory DB
    participant P as Payment service
    participant G as Payment gateway
    participant E as Event bus

    U->>B: Request seat
    B->>I: Atomic hold
    I-->>B: Hold confirmed
    B->>P: Initiate payment with idempotency key
    P->>G: Payment request
    G-->>P: Provider response
    G->>P: Signed callback
    P->>P: Verify signature and provider reference
    P->>B: Payment result
    B->>I: Confirm reservation
    I-->>B: Booking committed
    B->>E: Publish booking-confirmed event
    E-->>U: Ticket and notification workflow
~~~

### State and late callback handling

| Reservation | Payment | Action |
|---|---|---|
| HELD | PENDING | Await result within policy |
| HELD | SUCCESS | Confirm booking |
| HELD | FAILED | Release hold |
| EXPIRED | UNKNOWN | Reconcile with provider |
| EXPIRED | SUCCESS | Apply late-payment policy; refund or controlled recovery |
| BOOKED | SUCCESS | Issue ticket |

Required safeguards:
- Unique idempotency key per payment attempt.
- Persist provider reference and payment state.
- Verify callback signature and event authenticity.
- Process callbacks idempotently.
- Use transactional outbox for reliable event publication.
- Reconcile pending/ambiguous payments with the provider.
- Define late-payment, refund, and compensation behavior.
- Browser redirects are not proof of payment.

This is a distributed transaction; use a Saga-style workflow and explicit compensation rather than a cross-system database transaction.

## 8. Scale and database design

| Component | Scaling strategy |
|---|---|
| Static event/venue content | CloudFront cache |
| Waiting-room APIs | Stateless horizontal scaling |
| Queue state | Redis cluster with durable recovery log |
| Admission | Capacity-aware rate control |
| Booking API | Independent horizontal scaling |
| Inventory | Transactional database, event-aware partitioning |
| Payment workers | Bounded concurrency and provider limits |
| Notifications | Asynchronous Kafka/SQS consumers |

### Hot event and hot partition

One event can concentrate traffic on a single logical inventory partition. Mitigate with:
- Event-based partitioning where appropriate.
- Short atomic transactions and appropriate indexes.
- Cached venue layout and non-authoritative availability hints.
- Avoiding database polling from waiting-room clients.
- Bounded concurrency at the booking boundary.
- Load testing realistic contention on popular seats.
- Avoiding multi-region active-active writes for the same seat inventory unless conflict resolution and consistency are rigorously designed.

For an initial design, one authoritative inventory writer per event simplifies correctness.

## 9. Security and bot protection

Use layered controls:
- CloudFront and AWS WAF rate-based rules.
- Bot detection and risk-based challenges/CAPTCHA.
- Account verification and published eligibility rules.
- Device/session abuse detection.
- Signed queue tokens and replay controls.
- Server-side purchase limits.
- Payment fraud controls.

CAPTCHA alone is insufficient. IP-only controls can penalise legitimate users behind shared NAT.

## 10. AWS and EKS mapping

| Layer | Technology |
|---|---|
| CDN | CloudFront |
| WAF / bot protection | AWS WAF |
| API entry | API Gateway / ALB |
| Waiting room | Go/Java services on EKS |
| Queue state | ElastiCache for Redis |
| Durable events | Amazon MSK / SQS |
| Admission controller | EKS deployment |
| Booking service | EKS microservices |
| Inventory | Aurora PostgreSQL / RDS PostgreSQL |
| Payment | External payment gateway |
| Notifications | SNS / SQS / SES |
| Observability | Prometheus, Grafana, OpenTelemetry |
| Secrets | Secrets Manager and KMS |
| Delivery | Argo CD / progressive delivery |

### Kubernetes considerations

- Isolate waiting-room and booking workloads using separate resource budgets and scaling policies.
- HPA for stateless services.
- KEDA for event-driven consumers.
- Pod anti-affinity and topology spread across AZs.
- PDBs for critical services.
- Dedicated node pools where workload isolation is justified.
- Resource requests/limits and capacity headroom.
- Load tests, chaos/failure tests, and rehearsed admission throttling.

## 11. Failure scenarios

| Failure | Response |
|---|---|
| Redis unavailable | Pause admission or recover from durable queue log |
| Booking API overloaded | Reduce admission rate |
| PostgreSQL unavailable | Stop new reservations; do not claim inventory |
| Payment provider unavailable | Limit/pause payment initiation and preserve valid holds per policy |
| Delayed payment callback | Reconcile with provider |
| User disconnects | Reuse existing queue token |
| Duplicate booking request | Idempotency keys |
| Pod/node failure | Reschedule stateless workloads |
| AZ failure | Use surviving capacity and lower admission rate |
| Queue service recovery | Restore queue assignments from durable audit records |

## 12. Observability and SLOs

| Metric | Purpose |
|---|---|
| Waiting-room population | Demand |
| Queue admission rate | Backpressure |
| Queue wait time p50/p95 | User experience |
| Active booking sessions | Capacity |
| Reservation success rate | Inventory health |
| Reservation expiry rate | Abandonment |
| Double-booking count | Correctness invariant |
| Payment success/failure | Payment health |
| DB connections and DB load | Database saturation |
| Booking API p99 | User experience |
| Queue token rejection | Abuse and token health |

Critical invariant: confirmed bookings must never exceed sellable inventory.

Also measure payment-to-ticket consistency, reconciliation backlog, and notification delay.

## 13. Key architecture decisions

| Decision | Recommendation | Reason |
|---|---|---|
| Queue policy | Hybrid randomised + FIFO | Fairness and clear cutoff |
| Queue persistence | Redis + durable event log | Fast reads and recovery |
| Admission | Capacity-aware | Protects booking and payment systems |
| Inventory authority | Transactional PostgreSQL | Prevents overselling |
| Reservation | Atomic conditional update | Prevents double booking |
| Payment | Asynchronous Saga | Handles distributed failures |
| Event publication | Transactional outbox | Reliable event delivery |
| Multi-region writes | Single authoritative writer initially | Simpler correctness |
| Scaling | Separate queue and booking planes | Isolation and resilience |

## 14. Interview-ready answer

I would design the system around a virtual waiting room because allowing millions of users to directly access the booking service would overwhelm inventory and payment infrastructure.

CloudFront and WAF protect the edge. A waiting-room service manages eligibility, queue position, bot protection, and admission. For fairness, I would use a published hybrid policy: randomise the eligible pre-sale cohort at the sale cutoff, then append later arrivals FIFO. The admission controller releases users based on measured booking and payment capacity.

Admitted users receive a signed, short-lived token. The booking API validates it server-side. Seat ownership is controlled by an authoritative transactional database using atomic conditional reservations and temporary holds. Payment uses an asynchronous Saga with idempotency, verified callbacks, reconciliation, and compensation for late or failed payments.

The queue, booking, inventory, and payment workloads scale independently. I monitor queue wait time, admission rate, booking latency, database load, reservation success, payment health, and the invariant that confirmed bookings never exceed sellable inventory.

## 15. Principal Engineer follow-up drills

1. How do you make random queue allocation auditable and fair?
2. What happens if Redis fails during queue allocation?
3. How do you prevent queue-token replay or position manipulation?
4. How do you prevent two users from booking the same seat?
5. Payment succeeds but callback arrives after hold expiry—what happens?
6. PostgreSQL CPU reaches 95% while tickets remain—what does admission control do?
7. How do you handle one hot event partition?
8. How do you avoid duplicate Kafka consumer processing?
9. What happens during an AZ failure?
10. How do you prove confirmed bookings cannot exceed inventory?

## 16. Architecture challenge

A concert has 100,000 tickets and 5 million waiting users. At sale opening, the queue is randomised and admission begins. PostgreSQL CPU reaches 95%, booking latency rises to 10 seconds, and 70,000 tickets remain.

Expected engineering response:
- Reduce or pause admissions.
- Protect inventory and avoid unbounded retries.
- Identify whether the bottleneck is connections, query execution, locks, storage, or database capacity.
- Roll back or contain a release if it introduced the regression.
- Resume gradually only after downstream health gates recover.
