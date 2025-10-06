# 🚨 SQL Patterns That Cause ML Prediction Issues

Based on your ActMon system's `QueryPerformancePredictor`, here are SQL statement patterns that will cause problems:

## 🔴 **HIGH IMPACT Issues (ML flags as high-risk)**

### 1. **Multiple JOINs (> 3 joins)**
```sql
-- ❌ PROBLEMATIC - ML Impact: HIGH
SELECT * FROM orders o
JOIN customers c ON o.customer_id = c.id  
JOIN products p ON o.product_id = p.id
JOIN categories cat ON p.category_id = cat.id
JOIN suppliers s ON p.supplier_id = s.id
JOIN shipping sh ON o.shipping_id = sh.id;

-- ML Prediction: "Query has many JOINs. Consider breaking into smaller queries"
-- Performance Impact: Exponential complexity increase
```

### 2. **Complex WHERE Clauses (> 5 AND/OR conditions)**
```sql
-- ❌ PROBLEMATIC - ML Impact: HIGH  
SELECT * FROM transactions 
WHERE status = 'pending' 
  AND amount > 1000 
  AND created_date > '2023-01-01'
  AND customer_type IN ('premium', 'gold', 'platinum')
  AND payment_method = 'credit_card'
  AND region = 'US'
  AND currency = 'USD'
  AND risk_score < 50;

-- ML Prediction: "Complex WHERE clause. Ensure proper indexing"
-- Performance Impact: Full table scans likely
```

### 3. **Wildcard SELECT with Large Tables**
```sql
-- ❌ PROBLEMATIC - ML Impact: MEDIUM
SELECT * FROM user_activity_log;  -- 10M+ rows

-- ML Prediction: "Consider selecting specific columns instead of SELECT *"
-- Performance Impact: Excessive memory and network usage
```

## 🟡 **MEDIUM IMPACT Issues**

### 4. **Multiple Nested Subqueries (> 2 levels)**
```sql
-- ❌ PROBLEMATIC - ML Impact: MEDIUM
SELECT customer_name FROM customers 
WHERE id IN (
    SELECT customer_id FROM orders 
    WHERE total > (
        SELECT AVG(total) FROM orders 
        WHERE status IN (
            SELECT status FROM order_statuses 
            WHERE is_completed = 1
        )
    )
);

-- ML Prediction: "Multiple subqueries detected. Consider using JOINs or CTEs"
-- Performance Impact: Repeated execution of inner queries
```

### 5. **LIKE with Leading Wildcards**
```sql
-- ❌ PROBLEMATIC - ML Impact: MEDIUM
SELECT * FROM products WHERE description LIKE '%widget%';
SELECT * FROM users WHERE email LIKE '%@gmail.com';

-- ML Prediction: "LIKE with wildcards may not use indexes efficiently"
-- Performance Impact: Full table scan on text fields
```

### 6. **Heavy Aggregation Without LIMIT**
```sql
-- ❌ PROBLEMATIC - ML Impact: MEDIUM
SELECT 
    customer_id,
    COUNT(*) as order_count,
    SUM(total) as total_spent,
    AVG(total) as avg_order,
    MIN(order_date) as first_order,
    MAX(order_date) as last_order,
    STDDEV(total) as spend_variance
FROM orders 
GROUP BY customer_id;  -- No LIMIT on millions of customers

-- ML Prediction: High resource consumption predicted
-- Performance Impact: Memory intensive aggregation
```

## 🟢 **LOW IMPACT but ML-Detectable Issues**

### 7. **Missing LIMIT on Exploratory Queries**
```sql
-- ⚠️ MINOR - ML Impact: LOW
SELECT * FROM event_log ORDER BY timestamp DESC;  -- Could return millions

-- ML Prediction: "Consider adding LIMIT clause to avoid excessive rows"
-- Performance Impact: Unnecessary data transfer
```

### 8. **Excessive UNION Operations**
```sql
-- ⚠️ MINOR - ML Impact: LOW
SELECT name FROM customers 
UNION SELECT name FROM prospects 
UNION SELECT name FROM leads 
UNION SELECT name FROM partners
UNION SELECT name FROM vendors;

-- ML Detection: High UNION count
-- Performance Impact: Sorting and deduplication overhead
```

## 🚨 **ML Prediction Killers** (Break the ML system)

### 9. **Dynamic SQL (Variable Structure)**
```sql
-- ❌ BREAKS ML ANALYSIS
DECLARE @sql NVARCHAR(MAX) = 'SELECT * FROM ' + @table_name + ' WHERE ' + @condition;
EXEC sp_executesql @sql;

-- Why it breaks ML: 
-- - Query structure changes every time
-- - ML can't extract consistent features  
-- - TF-IDF vectorization fails
-- - No pattern recognition possible
```

### 10. **Inconsistent Query Formatting**
```sql
-- ❌ CONFUSES ML MODELS
-- Same logical query, different formats:
select*from users where id=1
SELECT * FROM users WHERE id = 1  
Select   *   From   Users   Where   Id   =   1

-- Why it breaks ML:
-- - Different tokenization results
-- - TF-IDF features vary significantly
-- - Query fingerprinting fails
-- - Performance patterns can't be matched
```

### 11. **Extremely Long Queries (> 10,000 characters)**
```sql
-- ❌ BREAKS FEATURE EXTRACTION
SELECT * FROM table1 WHERE id IN (1,2,3,4,5,6,7,8,9,10, /* ...9,990 more values... */ 9999,10000);

-- Why it breaks ML:
-- - Exceeds TF-IDF max_features limit (1000)
-- - Query length feature becomes outlier
-- - Memory issues in feature extraction
-- - Prediction accuracy degrades
```

## 🔍 **How ML Analyzes Your Queries**

Your system's `QueryPerformancePredictor` extracts these features:

### **Basic Features:**
- `query_length`: Character count
- `word_count`: Number of SQL tokens
- `table_count`: Number of tables involved

### **Complexity Features:**
- `join_count`: Number of JOIN operations
- `subquery_count`: Nested query depth  
- `where_conditions`: AND/OR condition count
- `aggregate_count`: COUNT, SUM, AVG, etc.

### **Performance-Critical Patterns:**
- `has_wildcard_select`: SELECT * usage
- `has_like`: LIKE operator usage
- `has_in_clause`: IN clause usage
- `has_limit`: LIMIT/TOP clause presence

### **TF-IDF Text Features:**
- 1000-dimensional vector of query text patterns
- Vocabulary built from historical queries
- Used for similarity matching

## 🎯 **ML-Optimized Query Guidelines**

### ✅ **DO: Write ML-Friendly Queries**
```sql
-- Consistent formatting
SELECT 
    customer_id,
    order_date,
    total_amount 
FROM orders 
WHERE order_date >= '2024-01-01'
  AND status = 'completed'
ORDER BY order_date DESC 
LIMIT 1000;
```

### ❌ **DON'T: Write ML-Hostile Queries**
```sql
-- Inconsistent, complex, unpredictable
select*from orders o join customers c on o.cust_id=c.id join(select prod_id,avg(price)avg_price from products where cat in(select id from cats where name like'%elect%')group by prod_id)p on o.prod_id=p.prod_id where o.date>='2024-01-01'and c.type in('A','B','C','D','E')and o.status='done'and p.avg_price>(select avg(price)*1.2 from products);
```

## 🚨 **Real-World Problem Queries** 

Based on your system's feature extraction, these query types will cause prediction issues:

1. **ETL/Migration Queries**: Massive INSERT/UPDATE statements
2. **Dynamic Dashboard Queries**: WHERE clauses built from user filters  
3. **Reporting Queries**: Complex aggregations across many tables
4. **Search Queries**: Multiple LIKE conditions with wildcards
5. **Audit Queries**: Deep historical analysis with many JOINs

## 🔧 **Fix Recommendations**

1. **Standardize Query Templates**: Use consistent formatting
2. **Limit Dynamic SQL**: Use parameterized queries instead
3. **Break Complex Queries**: Split into multiple simpler queries
4. **Add Performance Hints**: Use LIMIT, proper indexing
5. **Monitor ML Predictions**: Track accuracy for query optimization

Your ML system will provide the most accurate predictions for well-structured, consistent, and reasonably complex SQL queries! 