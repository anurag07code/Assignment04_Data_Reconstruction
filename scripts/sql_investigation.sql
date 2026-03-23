-- Part 5 – SQL Investigation
-- Run against: data/analytics/booking.db
-- Purpose: Exploratory analysis, operational performance, anomaly detection

-- =============================================================================
-- 1. RESERVATION COUNTS BY STATUS
-- Analyzes distribution of reservation statuses to understand booking lifecycle
-- =============================================================================
SELECT 
    status,
    COUNT(*) AS count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM reservations
GROUP BY status
ORDER BY count DESC;

-- =============================================================================
-- 2. REVENUE BY SERVICE CATEGORY (CONFIRMED + COMPLETED)
-- Examines revenue contribution by product category
-- =============================================================================
SELECT 
    s.category,
    COUNT(r.reservation_id) AS reservation_count,
    SUM(r.total_amount) AS total_revenue,
    AVG(r.total_amount) AS avg_booking_value
FROM reservations r
JOIN services s ON r.service_id = s.service_id
WHERE r.status IN ('CONFIRMED', 'COMPLETED')
  AND r.total_amount > 0
GROUP BY s.category
ORDER BY total_revenue DESC;

-- =============================================================================
-- 3. MONTHLY BOOKING TRENDS
-- Tracks booking volume and revenue over time for trend analysis
-- =============================================================================
SELECT 
    strftime('%Y-%m', booking_date) AS month,
    COUNT(*) AS bookings,
    SUM(CASE WHEN status IN ('CONFIRMED', 'COMPLETED') THEN total_amount ELSE 0 END) AS revenue
FROM reservations
WHERE total_amount > 0
GROUP BY strftime('%Y-%m', booking_date)
ORDER BY month;

-- =============================================================================
-- 4. RESERVATIONS WITHOUT TRANSACTIONS (DATA INTEGRITY)
-- Identifies confirmed reservations with no corresponding charge
-- =============================================================================
SELECT 
    r.reservation_id,
    r.customer_analytics_id,
    r.status,
    r.total_amount,
    r.booking_date
FROM reservations r
LEFT JOIN transactions t ON r.reservation_id = t.reservation_id AND t.transaction_type = 'CHARGE'
WHERE r.status IN ('CONFIRMED', 'COMPLETED')
  AND r.total_amount > 0
  AND t.transaction_id IS NULL
ORDER BY r.booking_date DESC
LIMIT 50;

-- =============================================================================
-- 5. TRANSACTIONS WITHOUT PAYMENTS (SETTLEMENT GAP)
-- Successful charges that lack payment records
-- =============================================================================
SELECT 
    t.transaction_id,
    t.reservation_id,
    t.amount,
    t.status,
    t.created_at
FROM transactions t
LEFT JOIN payments p ON t.transaction_id = p.transaction_id
WHERE t.transaction_type = 'CHARGE'
  AND t.status = 'SUCCESS'
  AND t.amount > 0
  AND p.payment_id IS NULL
ORDER BY t.created_at DESC
LIMIT 50;

-- =============================================================================
-- 6. CANCELLATION RATE BY SOURCE SYSTEM
-- Compares cancellation behavior across legacy systems
-- =============================================================================
SELECT 
    source_system,
    COUNT(*) AS total,
    SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled,
    ROUND(100.0 * SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancellation_pct
FROM reservations
GROUP BY source_system
ORDER BY cancellation_pct DESC;

-- =============================================================================
-- 7. REFUND COVERAGE FOR CANCELLATIONS
-- Checks if cancelled reservations have corresponding refund transactions
-- =============================================================================
SELECT 
    r.reservation_id,
    r.status,
    r.total_amount AS original_amount,
    COALESCE(SUM(CASE WHEN t.transaction_type = 'REFUND' THEN t.amount ELSE 0 END), 0) AS refund_amount
FROM reservations r
LEFT JOIN transactions t ON r.reservation_id = t.reservation_id
WHERE r.status = 'CANCELLED'
GROUP BY r.reservation_id
HAVING refund_amount = 0 AND original_amount > 0
LIMIT 50;

-- =============================================================================
-- 8. FAILED / PENDING TRANSACTIONS (OPERATIONAL ANOMALY)
-- Identifies transactions that did not complete successfully
-- =============================================================================
SELECT 
    status,
    COUNT(*) AS count,
    SUM(amount) AS total_amount
FROM transactions
WHERE transaction_type = 'CHARGE'
GROUP BY status
ORDER BY count DESC;

-- =============================================================================
-- 9. DATA QUALITY FLAGS SUMMARY
-- Summarizes records with known data quality issues
-- =============================================================================
SELECT 
    data_quality_flag,
    COUNT(*) AS count
FROM reservations
GROUP BY data_quality_flag;

-- =============================================================================
-- 10. RECONCILIATION GAP (PAYMENTS NOT RECONCILED)
-- Payments that have not been matched with finance
-- =============================================================================
SELECT 
    COUNT(*) AS unreconciled_count,
    SUM(t.amount) AS unreconciled_amount
FROM payments p
JOIN transactions t ON p.transaction_id = t.transaction_id
WHERE p.reconciled = 0
  AND t.transaction_type = 'CHARGE';

-- =============================================================================
-- 11. TOP CUSTOMERS BY REVENUE
-- Identifies highest-value customers for retention analysis
-- =============================================================================
SELECT 
    c.customer_analytics_id,
    c.email,
    c.country,
    COUNT(r.reservation_id) AS booking_count,
    SUM(r.total_amount) AS total_spent
FROM customers c
JOIN reservations r ON c.customer_analytics_id = r.customer_analytics_id
WHERE r.status IN ('CONFIRMED', 'COMPLETED')
  AND r.total_amount > 0
GROUP BY c.customer_analytics_id
ORDER BY total_spent DESC
LIMIT 20;

-- =============================================================================
-- 12. NO-SHOW RATE BY SERVICE CATEGORY
-- Examines no-show patterns by product type
-- =============================================================================
SELECT 
    s.category,
    COUNT(*) AS total,
    SUM(CASE WHEN r.status = 'NO_SHOW' THEN 1 ELSE 0 END) AS no_shows,
    ROUND(100.0 * SUM(CASE WHEN r.status = 'NO_SHOW' THEN 1 ELSE 0 END) / COUNT(*), 2) AS no_show_pct
FROM reservations r
JOIN services s ON r.service_id = s.service_id
GROUP BY s.category
ORDER BY no_show_pct DESC;
