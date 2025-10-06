# 🚨 Problematic SQL Patterns for ML Prediction

Based on the `QueryPerformancePredictor` analysis, here are SQL statement patterns that can cause performance issues and affect ML prediction accuracy:

## 🔴 **HIGH IMPACT Issues**

### 1. **Multiple JOINs (> 3 joins)**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM table1 t1
JOIN table2 t2 ON t1.id = t2.id
JOIN table3 t3 ON t2.id = t3.id  
JOIN table4 t4 ON t3.id = t4.id
JOIN table5 t5 ON t4.id = t5.id;

-- ✅ BETTER
-- Break into smaller queries or use CTEs
WITH joined_data AS (
    SELECT t1.*, t2.name FROM table1 t1
    JOIN table2 t2 ON t1.id = t2.id
)
SELECT * FROM joined_data WHERE condition;
```

### 2. **Complex WHERE Clauses (> 5 conditions)**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM orders 
WHERE status = 'active' 
  AND created_date > '2023-01-01'
  AND customer_type IN ('premium', 'gold')
  AND amount > 1000
  AND region = 'US'
  AND payment_method = 'credit'
  AND shipping_type = 'express';

-- ✅ BETTER
-- Use proper indexing and consider denormalization
SELECT * FROM orders 
WHERE status = 'active' 
  AND created_date > '2023-01-01'
  AND customer_segment = 'premium_us_express'; -- Pre-computed field
```

### 3. **Wildcard SELECT statements**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM large_table;

-- ✅ BETTER
SELECT id, name, email, status FROM large_table;
```

## 🟡 **MEDIUM IMPACT Issues**

### 4. **Multiple Subqueries (> 2 subqueries)**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM customers c
WHERE c.id IN (
    SELECT customer_id FROM orders o
    WHERE o.total > (
        SELECT AVG(total) FROM orders 
        WHERE status = 'completed'
    )
    AND o.date > (
        SELECT MAX(date) - INTERVAL 30 DAY 
        FROM promotions
    )
);

-- ✅ BETTER
WITH avg_order AS (
    SELECT AVG(total) as avg_total 
    FROM orders WHERE status = 'completed'
),
recent_promo AS (
    SELECT MAX(date) - INTERVAL 30 DAY as cutoff_date
    FROM promotions
)
SELECT DISTINCT c.* FROM customers c
JOIN orders o ON c.id = o.customer_id
CROSS JOIN avg_order, recent_promo
WHERE o.total > avg_order.avg_total 
  AND o.date > recent_promo.cutoff_date;
```

### 5. **LIKE with Leading Wildcards**
```sql
-- ❌ PROBLEMATIC
SELECT * FROM products WHERE name LIKE '%widget%';

-- ✅ BETTER
-- Use full-text search or specific patterns
SELECT * FROM products WHERE name LIKE 'widget%';
-- OR use full-text search
SELECT * FROM products WHERE MATCH(name) AGAINST('widget' IN BOOLEAN MODE);
```

### 6. **Complex CASE Statements**
```sql
-- ❌ PROBLEMATIC
SELECT 
    customer_id,
    CASE 
        WHEN status = 'A' AND region = 'US' AND amount > 1000 THEN 'Premium US'
        WHEN status = 'A' AND region = 'EU' AND amount > 800 THEN 'Premium EU'
        WHEN status = 'B' AND amount > 500 THEN 'Standard High'
        WHEN status = 'C' OR amount < 100 THEN 'Basic'
        ELSE 'Unknown'
    END as customer_segment
FROM customers;

-- ✅ BETTER
-- Pre-compute segments or use lookup tables
SELECT customer_id, segment_name 
FROM customers c
JOIN customer_segments cs ON c.segment_id = cs.id;
```

## 🟢 **LOW IMPACT Issues**

### 7. **Missing LIMIT Clauses in Exploratory Queries**
```sql
-- ❌ PROBLEMATIC (for exploration)
SELECT * FROM large_transaction_table ORDER BY date DESC;

-- ✅ BETTER
SELECT * FROM large_transaction_table ORDER BY date DESC LIMIT 100;
```

### 8. **Unnecessary DISTINCT**
```sql
-- ❌ PROBLEMATIC
SELECT DISTINCT customer_id FROM orders; -- when customer_id is already unique per order

-- ✅ BETTER
SELECT customer_id FROM orders GROUP BY customer_id; -- if you need aggregation
-- OR just
SELECT customer_id FROM orders; -- if no duplicates expected
```

## 🚨 **ML Prediction Killers** (Patterns that break ML models)

### 9. **Dynamic SQL with Variable Structure**
```sql
-- ❌ PROBLEMATIC - ML can't pattern match
EXEC sp_executesql N'SELECT * FROM ' + @table_name + ' WHERE ' + @dynamic_where;

-- ✅ BETTER
-- Use parameterized queries with consistent structure
SELECT * FROM known_table WHERE column1 = @param1 AND column2 = @param2;
```

### 10. **Inconsistent Query Formatting**
```sql
-- ❌ PROBLEMATIC - Same logic, different formatting confuses ML
select*from users where id=1;
SELECT * FROM users WHERE id = 1;
Select   *   From   Users   Where   Id   =   1;

-- ✅ BETTER
-- Use consistent formatting (use a SQL formatter)
SELECT * FROM users WHERE id = 1;
```

### 11. **Extremely Long Queries (> 10,000 characters)**
```sql
-- ❌ PROBLEMATIC
-- Massive queries with hundreds of UNION statements or huge IN clauses
SELECT * FROM table1 WHERE id IN (1,2,3,...,10000 values...);

-- ✅ BETTER
-- Use temporary tables or batch processing
CREATE TEMPORARY TABLE temp_ids (id INT);
INSERT INTO temp_ids VALUES (1),(2),(3)...; -- batch inserts
SELECT * FROM table1 t1 JOIN temp_ids ti ON t1.id = ti.id;
```

## 🔧 **ML-Specific Recommendations**

### Query Features That ML Tracks:
- **Query Length**: Keep reasonable (< 5000 chars)
- **Word Count**: Avoid overly verbose queries
- **JOIN Count**: ML flags > 3 JOINs as high-risk
- **Subquery Depth**: > 2 levels flagged as complex
- **Aggregate Functions**: Excessive aggregation affects prediction
- **Table Count**: Too many tables in FROM clause

### Patterns That Improve ML Accuracy:
1. **Consistent Naming**: Use consistent table/column aliases
2. **Standard Keywords**: Stick to common SQL patterns
3. **Parameterized Queries**: Better than dynamic SQL
4. **Proper Formatting**: Consistent spacing and case
5. **Logical Structure**: Clear query flow and organization

## 🎯 **Best Practices for ML-Friendly SQL**

1. **Standardize Query Templates**
2. **Use Query Builders/ORMs when possible**
3. **Implement Query Review Process**
4. **Monitor Query Performance Metrics**
5. **Use Execution Plans for optimization**
6. **Regular Query Analysis and Cleanup**

This analysis is based on the ML system's feature extraction patterns and optimization suggestions. Queries that deviate significantly from these patterns may receive less accurate performance predictions. 