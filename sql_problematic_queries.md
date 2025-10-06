# 🚨 SQL Queries That Cause ML Prediction Issues

Based on your ActMon system's query analyzer, here are SQL patterns that will cause problems:

## 🔴 **HIGH IMPACT Issues (Critical for ML)**

### 1. **Multiple JOINs (> 3 tables)**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM orders o
JOIN customers c ON o.customer_id = c.id  
JOIN products p ON o.product_id = p.id
JOIN categories cat ON p.category_id = cat.id
JOIN suppliers s ON p.supplier_id = s.id
JOIN shipping sh ON o.shipping_id = sh.id;

-- ML flags: join_count > 3, complexity HIGH
-- Prediction: High execution time, resource intensive
```

### 2. **Complex WHERE Conditions (> 5 AND/OR)**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM transactions 
WHERE status = 'active' 
  AND amount > 1000 
  AND date >= '2025-01-01'
  AND type = 'premium'
  AND method IN ('card', 'bank')
  AND region = 'US'
  AND category = 'electronics';

-- ML flags: where_conditions > 5
-- Prediction: Poor index utilization
```

### 3. **SELECT * Queries**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM large_table;
SELECT * FROM users u JOIN orders o ON u.id = o.user_id;

-- ML flags: has_wildcard_select = 1
-- Prediction: Unpredictable memory usage
```

## 🟡 **MEDIUM IMPACT Issues**

### 4. **Multiple Subqueries**
```sql
-- ❌ PROBLEMATIC
SELECT customer_id, 
       (SELECT COUNT(*) FROM orders WHERE customer_id = c.id),
       (SELECT AVG(amount) FROM payments WHERE customer_id = c.id),
       (SELECT MAX(date) FROM activities WHERE customer_id = c.id)
FROM customers c;

-- ML flags: subquery_count > 2
-- Prediction: Nested execution complexity
```

### 5. **LIKE with Wildcards**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM products WHERE name LIKE '%phone%';
SELECT * FROM users WHERE email LIKE '%@gmail.com';

-- ML flags: has_like = 1 with wildcards
-- Prediction: Full table scan likely
```

### 6. **No LIMIT on Large Tables**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM transaction_log ORDER BY date DESC;
SELECT user_id, COUNT(*) FROM page_views GROUP BY user_id;

-- ML flags: has_limit = 0, is_select = 1
-- Prediction: Unbounded result set
```

## 🟢 **PATTERNS THE ML SYSTEM DETECTS**

Your ML system analyzes these SQL features:

| **Pattern** | **ML Feature** | **Risk Level** |
|-------------|----------------|----------------|
| `SELECT *` | `has_wildcard_select` | HIGH |
| Multiple JOINs | `join_count > 3` | HIGH |
| Complex WHERE | `where_conditions > 5` | HIGH |
| Subqueries | `subquery_count > 2` | MEDIUM |
| LIKE wildcards | `has_like = 1` | MEDIUM |
| No LIMIT | `has_limit = 0` | MEDIUM |
| Many CASE statements | `case_count > 3` | MEDIUM |
| UNION operations | `union_count > 1` | MEDIUM |

## 🔥 **EXTREME CASES (Avoid)**

### 7. **Cartesian Products**
```sql
-- ❌ NEVER DO THIS
SELECT * FROM users, orders, products;
-- Creates massive result set: users × orders × products
```

### 8. **Nested OR Conditions**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM orders 
WHERE (status = 'pending' OR status = 'processing')
  AND (region = 'US' OR region = 'CA')
  AND (amount > 1000 OR priority = 'high')
  AND (customer_type = 'premium' OR discount > 0.2);

-- ML prediction: Index optimization impossible
```

## 📊 **ML PREDICTION BEHAVIOR**

When these patterns are detected, the ML system will:

1. **Predict slow execution** (> 10 seconds)
2. **Flag high resource usage** (CPU/Memory intensive)
3. **Assign slow query probability** (> 70%)
4. **Generate optimization warnings**

## ✅ **ML-FRIENDLY ALTERNATIVES**

### Better JOIN Strategy:
```sql
-- ✅ GOOD: Limit JOINs and use CTEs
WITH order_details AS (
    SELECT o.*, c.name as customer_name 
    FROM orders o JOIN customers c ON o.customer_id = c.id
)
SELECT * FROM order_details WHERE condition LIMIT 100;
```

### Better WHERE Conditions:
```sql
-- ✅ GOOD: Use compound indexes
SELECT id, name, amount FROM orders 
WHERE (status, region, date) = ('active', 'US', '2025-01-01')
LIMIT 50;
```

### Better Subquery Handling:
```sql
-- ✅ GOOD: Use window functions
SELECT 
    customer_id,
    COUNT(*) OVER (PARTITION BY customer_id) as order_count,
    AVG(amount) OVER (PARTITION BY customer_id) as avg_amount
FROM orders;
```

## 🎯 **QUICK ML COMPATIBILITY CHECK**

Before running a query, verify:
- ✅ Specific columns (not SELECT *)
- ✅ ≤ 3 JOINs per query
- ✅ ≤ 5 WHERE conditions
- ✅ LIMIT clause present
- ✅ No leading wildcard LIKE
- ✅ Proper indexing on WHERE columns

Your ActMon ML system will automatically score these patterns and predict performance issues! 🤖 