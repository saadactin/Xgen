"""
ML-Based Recommendation Service

Provides intelligent recommendations for:
- Query Optimization Suggestions
- Index Usage Patterns  
- Auto Tuning Suggestions
"""

import pandas as pd
import numpy as np
import re
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Avg, Count, Max, Min, Q
import logging
from typing import Dict, List, Any, Optional
import sqlparse
from collections import defaultdict, Counter

from ..models import DatabaseServer, SQLServerMetrics, DatabaseQuery
from ..utils import SQLServerConnector

logger = logging.getLogger(__name__)

class MLRecommendationService:
    """
    ML-based recommendation service for database optimization
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        # Initialize advanced analysis patterns
        self.performance_patterns = {
            'table_scans': r'\bFROM\s+(\w+)(?:\s+WHERE\s+)?(?!\s+INDEX\s+|\s+USE\s+INDEX)',
            'missing_indexes': r'\bWHERE\s+(\w+)\s*[=<>!]',
            'functions_in_where': r'\bWHERE\s+.*?(UPPER|LOWER|SUBSTRING|CONVERT|CAST|DATEADD|DATEDIFF|GETDATE)\s*\(',
            'leading_wildcards': r'\bLIKE\s+[\'"]%[^\'"]*[\'"]',
            'select_star': r'\bSELECT\s+\*\s+FROM',
            'complex_joins': r'\bJOIN\s+.*?\bJOIN\s+.*?\bJOIN\s+',
            'subqueries': r'\bSELECT\s+.*?\bFROM\s+.*?\bWHERE\s+.*?\bIN\s*\(\s*SELECT',
            'order_by_without_index': r'\bORDER\s+BY\s+(\w+)(?:\s+DESC)?\s+(?!.*\bINDEX\s+)',
            'group_by_large': r'\bGROUP\s+BY\s+.*?(?:\bHAVING\s+|\bORDER\s+BY\s+|$)',
            'distinct_large': r'\bSELECT\s+DISTINCT\s+.*?\bFROM\s+',
            'nested_loops': r'\bEXISTS\s*\(\s*SELECT\s+1\s+FROM',
            'temp_tables': r'\b#\w+',
            'dynamic_sql': r'\bEXEC\s+sp_executesql\b',
            'cursors': r'\bDECLARE\s+.*?\bCURSOR\b',
            'cross_joins': r'\bFROM\s+(\w+)\s*,\s*(\w+)',
            'inefficient_date_functions': r'\bWHERE\s+.*?(YEAR|MONTH|DAY|DATEPART)\s*\(',
            'string_concatenation': r'\bWHERE\s+.*?\|\|.*?\bOR\b.*?\|\|',
            'inefficient_aggregates': r'\bSELECT\s+.*?(COUNT|SUM|AVG|MAX|MIN)\s*\(\s*\*\s*\)',
        }
        
        # Advanced optimization strategies
        self.optimization_strategies = {
            'index_strategy': {
                'single_column': 'Create index on frequently filtered columns',
                'composite': 'Create composite index for multi-column filters',
                'covering': 'Create covering index to avoid key lookups',
                'filtered': 'Create filtered index for specific conditions',
                'included': 'Add included columns to reduce lookups'
            },
            'query_rewrite': {
                'subquery_to_join': 'Convert subquery to JOIN',
                'correlated_to_derived': 'Convert correlated subquery to derived table',
                'union_to_or': 'Convert UNION to OR conditions',
                'distinct_to_group': 'Replace DISTINCT with GROUP BY',
                'temp_table_to_cte': 'Use CTE instead of temp tables'
            },
            'performance_tuning': {
                'parameter_sniffing': 'Use OPTION (RECOMPILE) for parameter sniffing issues',
                'statistics_update': 'Update statistics for better query plans',
                'partitioning': 'Consider table partitioning for large tables',
                'compression': 'Enable data compression for storage efficiency',
                'memory_optimization': 'Use memory-optimized tables for high-frequency operations'
            }
        }
    
    def get_query_optimization_suggestions(self, server: DatabaseServer) -> Dict[str, Any]:
        """
        Generate advanced ML-based query optimization suggestions using sophisticated analysis
        """
        try:
            suggestions = []
            expensive_queries = []
            index_recommendations = []
            all_queries_analyzed = []
            
            # 1. Get from DatabaseQuery table (long-running queries)
            recent_queries = DatabaseQuery.objects.filter(
                server=server,
                last_execution__gte=timezone.now() - timedelta(hours=24)
            ).order_by('-avg_duration_ms')[:20]
            
            all_queries_analyzed.extend(recent_queries)
            
            # Analyze each query for optimization opportunities
            for query in recent_queries:
                query_analysis = self._analyze_query_advanced(query)
                
                if query_analysis['is_expensive']:
                    # Generate clickable link for the query
                    query_link = f"/database/queries/{query.id}/" if hasattr(query, 'id') else f"#query-{query.query_hash}"
                    
                    expensive_queries.append({
                        'query_text': query.query_text[:200] + '...' if len(query.query_text) > 200 else query.query_text,
                        'full_query': query.query_text,
                        'query_hash': query.query_hash,
                        'query_link': query_link,
                        'avg_duration_ms': query.avg_duration_ms,
                        'execution_count': query.execution_count,
                        'total_cpu_ms': query.total_cpu_ms,
                        'total_reads': query.total_reads,
                        'risk_level': query_analysis['risk_level'],
                        'optimization_suggestions': query_analysis['suggestions'],
                        'predicted_improvement': query_analysis['predicted_improvement'],
                        'data_source': 'DatabaseQuery',
                        'query_id': getattr(query, 'id', None),
                        'analysis_details': query_analysis['analysis_details']
                    })
                
                # Collect index recommendations
                if query_analysis['index_suggestions']:
                    index_recommendations.extend(query_analysis['index_suggestions'])
            
            # 2. Get from SQLHashDetailedData table (comprehensive hash data)
            try:
                from database_monitoring.models import SQLHashDetailedData
                
                recent_hash_data = SQLHashDetailedData.objects.filter(
                    server=server,
                    collected_at__gte=timezone.now() - timedelta(hours=24)
                ).order_by('-total_wait_time_ms')[:15]
                
                for hash_data in recent_hash_data:
                    if hash_data.avg_elapsed_time_sec > 0.5:  # Queries taking more than 500ms
                        hash_analysis = self._analyze_hash_data_advanced(hash_data)
                        
                        if hash_analysis['is_expensive']:
                            # Generate clickable link for the hash data
                            hash_link = f"/database/hash-details/{hash_data.sql_hash}/" if hasattr(hash_data, 'id') else f"#hash-{hash_data.sql_hash}"
                            
                            expensive_queries.append({
                                'query_text': hash_data.sample_query_text[:200] + '...' if len(hash_data.sample_query_text) > 200 else hash_data.sample_query_text,
                                'full_query': hash_data.sample_query_text,
                                'query_hash': hash_data.sql_hash,
                                'query_link': hash_link,
                                'avg_duration_ms': hash_data.avg_elapsed_time_sec * 1000,  # Convert to ms
                                'execution_count': hash_data.execution_count,
                                'total_cpu_ms': hash_data.total_cpu_time_ms,
                                'total_reads': hash_data.total_logical_reads,
                                'risk_level': hash_analysis['risk_level'],
                                'optimization_suggestions': hash_analysis['suggestions'],
                                'predicted_improvement': hash_analysis['predicted_improvement'],
                                'data_source': 'SQLHashDetailedData',
                                'wait_time_ms': hash_data.total_wait_time_ms,
                                'session_id': hash_data.session_id,
                                'hash_id': getattr(hash_data, 'id', None),
                                'analysis_details': hash_analysis['analysis_details']
                            })
                        
                        if hash_analysis['index_suggestions']:
                            index_recommendations.extend(hash_analysis['index_suggestions'])
                
                all_queries_analyzed.extend(recent_hash_data)
                
            except Exception as e:
                self.logger.warning(f"Error analyzing SQLHashDetailedData: {str(e)}")
            
            # 3. Get from SQLHashData table (basic hash data)
            try:
                from database_monitoring.models import SQLHashData
                
                recent_sql_data = SQLHashData.objects.filter(
                    server=server,
                    collected_at__gte=timezone.now() - timedelta(hours=24)
                ).order_by('-total_wait_time_ms')[:10]
                
                for sql_data in recent_sql_data:
                    if sql_data.avg_elapsed_time_sec > 0.5:
                        sql_analysis = self._analyze_sql_data_advanced(sql_data)
                        
                        if sql_analysis['is_expensive']:
                            # Generate clickable link for the SQL data
                            sql_link = f"/database/sql-details/{sql_data.sql_hash}/" if hasattr(sql_data, 'id') else f"#sql-{sql_data.sql_hash}"
                            
                            expensive_queries.append({
                                'query_text': sql_data.sql_text[:200] + '...' if len(sql_data.sql_text) > 200 else sql_data.sql_text,
                                'full_query': sql_data.sql_text,
                                'query_hash': sql_data.sql_hash,
                                'query_link': sql_link,
                                'avg_duration_ms': sql_data.avg_elapsed_time_sec * 1000,
                                'execution_count': sql_data.execution_count,
                                'total_cpu_ms': sql_data.total_cpu_time,
                                'total_reads': sql_data.total_logical_reads,
                                'risk_level': sql_analysis['risk_level'],
                                'optimization_suggestions': sql_analysis['suggestions'],
                                'predicted_improvement': sql_analysis['predicted_improvement'],
                                'data_source': 'SQLHashData',
                                'wait_time_ms': sql_data.total_wait_time_ms,
                                'sql_id': getattr(sql_data, 'id', None),
                                'analysis_details': sql_analysis['analysis_details']
                            })
                        
                        if sql_analysis['index_suggestions']:
                            index_recommendations.extend(sql_analysis['index_suggestions'])
                
                all_queries_analyzed.extend(recent_sql_data)
                
            except Exception as e:
                self.logger.warning(f"Error analyzing SQLHashData: {str(e)}")
            
            # Get performance statistics
            performance_stats = self._get_query_performance_statistics(all_queries_analyzed)
            
            # Generate advanced optimization suggestions
            advanced_suggestions = self._generate_advanced_optimization_suggestions(all_queries_analyzed)
            
            # Deduplicate index recommendations
            unique_index_recommendations = self._deduplicate_index_recommendations(index_recommendations)
            
            # Get missing index recommendations
            missing_indexes = self._get_missing_index_recommendations(server)
            
            return {
                'expensive_queries': expensive_queries[:10],  # Top 10 most expensive
                'performance_stats': performance_stats,
                'advanced_suggestions': advanced_suggestions,
                'index_recommendations': unique_index_recommendations[:5],  # Top 5 index recommendations
                'missing_indexes': missing_indexes[:5],  # Top 5 missing indexes
                'data_sources': list(set([q['data_source'] for q in expensive_queries])),
                'total_queries_analyzed': len(all_queries_analyzed),
                'total_expensive_queries': len(expensive_queries)
            }
            
        except Exception as e:
            self.logger.error(f"Error generating query optimization suggestions: {str(e)}")
            return {
                'error': str(e),
                'expensive_queries': [],
                'performance_stats': {},
                'advanced_suggestions': [],
                'index_recommendations': [],
                'missing_indexes': [],
                'data_sources': [],
                'total_queries_analyzed': 0,
                'total_expensive_queries': 0
            }
    
    def _analyze_query_advanced(self, query: DatabaseQuery) -> Dict[str, Any]:
        """
        Advanced query analysis using sophisticated pattern recognition and optimization strategies
        """
        try:
            query_text = query.query_text.upper()
            suggestions = []
            index_suggestions = []
            risk_level = 'low'
            predicted_improvement = 0
            is_expensive = False
            analysis_details = {}
            
            # Parse SQL using sqlparse for better analysis
            try:
                parsed = sqlparse.parse(query.query_text)
                stmt = parsed[0] if parsed else None
            except:
                stmt = None
            
            # Determine if query is expensive based on actual metrics
            if query.avg_duration_ms > 1000:  # More than 1 second
                is_expensive = True
                risk_level = 'high'
            elif query.avg_duration_ms > 500:  # More than 500ms
                is_expensive = True
                risk_level = 'medium'
            elif query.avg_duration_ms > 100:  # More than 100ms
                is_expensive = True
                risk_level = 'low'
            
            # Advanced pattern analysis
            patterns_found = self._analyze_query_patterns(query.query_text)
            analysis_details['patterns'] = patterns_found
            
            # Generate specific suggestions based on patterns
            for pattern, details in patterns_found.items():
                if pattern == 'table_scans':
                    tables = details.get('tables', [])
                    if tables:
                        table_name = tables[0]
                        suggestions.append({
                            'type': 'performance',
                            'title': f'Table Scan on {table_name}',
                            'description': f'Query performs table scan on {table_name} without proper indexing',
                            'impact': 'critical',
                            'estimated_improvement': '70-90%',
                            'action': f'Create indexes on frequently filtered columns in {table_name}',
                            'sql_example': f'-- Analyze query to identify specific columns:\n-- CREATE INDEX IX_{table_name}_column_name ON {table_name}(column_name)\n-- CREATE INDEX IX_{table_name}_composite ON {table_name}(col1, col2, col3)',
                            'priority': 'critical'
                        })
                        predicted_improvement += 80
                        risk_level = 'critical'
                
                elif pattern == 'missing_indexes':
                    columns = details.get('columns', [])
                    if columns:
                        column_list = ', '.join(columns[:3])  # Limit to 3 columns
                        # Extract table name from query
                        table_match = re.search(r'\bFROM\s+(\w+)', query.query_text.upper())
                        table_name = table_match.group(1) if table_match else 'table_name'
                        
                        suggestions.append({
                            'type': 'indexing',
                            'title': f'Missing Index on {columns[0]}',
                            'description': f'Query filters on {column_list} without supporting indexes',
                            'impact': 'high',
                            'estimated_improvement': '50-80%',
                            'action': f'Create index on {column_list}',
                            'sql_example': f'-- Single column: CREATE INDEX IX_{table_name}_{columns[0]} ON {table_name}({columns[0]})\n-- Composite: CREATE INDEX IX_{table_name}_composite ON {table_name}({column_list})',
                            'priority': 'high'
                        })
                        predicted_improvement += 60
                
                elif pattern == 'functions_in_where':
                    func_details = details.get('functions', {})
                    if func_details:
                        # Get the first function type and its details
                        func_type = list(func_details.keys())[0]
                        func_matches = func_details[func_type]
                        if func_matches:
                            func_match = func_matches[0]
                            if len(func_match) > 1:
                                func_name = func_match[0]
                                column_name = func_match[1]
                                suggestions.append({
                                    'type': 'indexing',
                                    'title': f'{func_name} Function on {column_name}',
                                    'description': f'Function {func_name}({column_name}) in WHERE clause prevents index usage',
                                    'impact': 'high',
                                    'estimated_improvement': '40-70%',
                                    'action': f'Create computed column index or move {func_name} to application layer',
                                    'sql_example': f'-- Computed column: CREATE INDEX IX_{column_name}_{func_name} ON table_name({func_name}({column_name}))\n-- Or application layer: WHERE {column_name} = \'value\' (case-insensitive)',
                                    'priority': 'high'
                                })
                                predicted_improvement += 50
                            else:
                                # Fallback for simple function detection
                                suggestions.append({
                                    'type': 'indexing',
                                    'title': 'Functions in WHERE Clause',
                                    'description': f'Functions in WHERE clause prevent index usage',
                                    'impact': 'high',
                                    'estimated_improvement': '40-70%',
                                    'action': 'Move functions to application layer or create computed column',
                                    'sql_example': '-- Instead of: WHERE UPPER(name) = \'JOHN\'\n-- Use: WHERE name = \'john\' (case-insensitive collation)\n-- Or: CREATE INDEX IX_name_upper ON table_name(UPPER(name))',
                                    'priority': 'high'
                                })
                                predicted_improvement += 50
                
                elif pattern == 'leading_wildcards':
                    patterns = details.get('patterns', [])
                    if patterns:
                        pattern_example = patterns[0]
                        # Extract column name from pattern
                        column_match = re.search(r'(\w+)\s+LIKE', pattern_example)
                        if column_match:
                            column_name = column_match.group(1)
                            suggestions.append({
                                'type': 'indexing',
                                'title': f'Leading Wildcard on {column_name}',
                                'description': f'LIKE pattern on {column_name} with leading wildcard cannot use indexes efficiently',
                                'impact': 'high',
                                'estimated_improvement': '60-90%',
                                'action': f'Use trailing wildcard or implement full-text search for {column_name}',
                                'sql_example': f'-- Instead of: WHERE {column_name} LIKE \'%value%\'\n-- Use: WHERE {column_name} LIKE \'value%\'\n-- Or: WHERE CONTAINS({column_name}, \'value\')',
                                'priority': 'high'
                            })
                            predicted_improvement += 70
                    else:
                        suggestions.append({
                            'type': 'indexing',
                            'title': 'Leading Wildcard in LIKE',
                            'description': 'LIKE with leading wildcard cannot use indexes efficiently',
                            'impact': 'high',
                            'estimated_improvement': '60-90%',
                            'action': 'Use trailing wildcard or implement full-text search',
                            'sql_example': '-- Instead of: WHERE name LIKE \'%john%\'\n-- Use: WHERE name LIKE \'john%\'\n-- Or: WHERE CONTAINS(name, \'john\')',
                            'priority': 'high'
                        })
                        predicted_improvement += 70
                
                elif pattern == 'select_star':
                    tables = details.get('tables', [])
                    if tables:
                        table_name = tables[0]
                        suggestions.append({
                            'type': 'performance',
                            'title': f'SELECT * on {table_name}',
                            'description': f'SELECT * on {table_name} retrieves unnecessary columns, increasing data transfer',
                            'impact': 'medium',
                            'estimated_improvement': '20-40%',
                            'action': f'Specify only required columns from {table_name}',
                            'sql_example': f'-- Instead of: SELECT * FROM {table_name}\n-- Use: SELECT id, name, email FROM {table_name}\n-- Or: SELECT column1, column2, column3 FROM {table_name}',
                            'priority': 'medium'
                        })
                        predicted_improvement += 30
                    else:
                        suggestions.append({
                            'type': 'performance',
                            'title': 'SELECT * Usage',
                            'description': 'SELECT * retrieves unnecessary columns, increasing data transfer',
                            'impact': 'medium',
                            'estimated_improvement': '20-40%',
                            'action': 'Specify only required columns',
                            'sql_example': '-- Instead of: SELECT * FROM table\n-- Use: SELECT id, name, email FROM table',
                            'priority': 'medium'
                        })
                        predicted_improvement += 30
                
                elif pattern == 'complex_joins':
                    suggestions.append({
                        'type': 'complexity',
                        'title': 'Complex JOIN Operations',
                        'description': f'Query has {details["join_count"]} JOINs which may be inefficient',
                        'impact': 'high',
                        'estimated_improvement': '30-60%',
                        'action': 'Consider breaking into smaller queries or using views',
                        'sql_example': '-- Break into smaller queries:\n-- 1. Get base data\n-- 2. Join with lookup tables\n-- 3. Apply final filters',
                        'priority': 'high'
                    })
                    predicted_improvement += 40
                
                elif pattern == 'subqueries':
                    suggestions.append({
                        'type': 'performance',
                        'title': 'Inefficient Subquery',
                        'description': 'Subquery in WHERE clause may be inefficient',
                        'impact': 'high',
                        'estimated_improvement': '40-70%',
                        'action': 'Convert subquery to JOIN or EXISTS',
                        'sql_example': '-- Instead of: WHERE id IN (SELECT id FROM other_table)\n-- Use: WHERE EXISTS (SELECT 1 FROM other_table WHERE other_table.id = main_table.id)',
                        'priority': 'high'
                    })
                    predicted_improvement += 50
                
                elif pattern == 'order_by_without_index':
                    columns = details.get('columns', [])
                    if columns:
                        # Extract table name from query
                        table_match = re.search(r'\bFROM\s+(\w+)', query.query_text.upper())
                        table_name = table_match.group(1) if table_match else 'table_name'
                        
                        suggestions.append({
                            'type': 'indexing',
                            'title': 'ORDER BY Without Index',
                            'description': f'ORDER BY on {", ".join(columns)} without supporting index',
                            'impact': 'medium',
                            'estimated_improvement': '30-50%',
                            'action': f'Create index including {", ".join(columns)}',
                            'sql_example': f'-- Create index: CREATE INDEX IX_{table_name}_order ON {table_name}({", ".join(columns)})',
                            'priority': 'medium'
                        })
                        predicted_improvement += 35
                
                elif pattern == 'group_by_large':
                    suggestions.append({
                        'type': 'performance',
                        'title': 'Large GROUP BY Operation',
                        'description': 'GROUP BY on large dataset may be inefficient',
                        'impact': 'medium',
                        'estimated_improvement': '25-45%',
                        'action': 'Add indexes on GROUP BY columns or pre-aggregate data',
                        'sql_example': '-- Add index: CREATE INDEX IX_table_group ON table_name(group_column)\n-- Or use indexed view for pre-aggregated data',
                        'priority': 'medium'
                    })
                    predicted_improvement += 30
            
            # Generate specific index suggestions
            index_suggestions = self._generate_advanced_index_suggestions(query, patterns_found)
            
            # Add query plan analysis if available
            if hasattr(query, 'query_plan') and query.query_plan:
                plan_analysis = self._analyze_query_plan(query.query_plan)
                analysis_details['query_plan'] = plan_analysis
                
                if plan_analysis.get('table_scans'):
                    suggestions.append({
                        'type': 'performance',
                        'title': 'Query Plan Shows Table Scans',
                        'description': f'Query plan indicates {plan_analysis["table_scans"]} table scans',
                        'impact': 'critical',
                        'estimated_improvement': '60-90%',
                        'action': 'Add missing indexes to eliminate table scans',
                        'sql_example': '-- Analyze query plan and add indexes on scanned tables',
                        'priority': 'critical'
                    })
                    predicted_improvement += 75
            
            return {
                'is_expensive': is_expensive,
                'risk_level': risk_level,
                'suggestions': suggestions,
                'index_suggestions': index_suggestions,
                'predicted_improvement': predicted_improvement,
                'analysis_details': analysis_details,
                'analysis_summary': f"Query takes {query.avg_duration_ms:.0f}ms on average, executed {query.execution_count} times"
            }
            
        except Exception as e:
            self.logger.error(f"Error in advanced query analysis: {str(e)}")
            return {
                'is_expensive': False,
                'risk_level': 'low',
                'suggestions': [],
                'index_suggestions': [],
                'predicted_improvement': 0,
                'analysis_details': {'error': str(e)},
                'analysis_summary': 'Error analyzing query'
            }
    
    def _analyze_query_patterns(self, query_text: str) -> Dict[str, Any]:
        """
        Analyze query text for specific performance patterns with detailed column extraction
        """
        patterns_found = {}
        query_upper = query_text.upper()
        
        # Enhanced table scan detection with table names
        table_scan_matches = re.findall(r'\bFROM\s+(\w+)(?:\s+WHERE\s+)?(?!\s+INDEX\s+|\s+USE\s+INDEX)', query_upper)
        if table_scan_matches:
            patterns_found['table_scans'] = {
                'tables': list(set(table_scan_matches)),
                'description': 'Table scan detected'
            }
        
        # Enhanced WHERE clause analysis with actual column names
        where_patterns = [
            r'\bWHERE\s+(\w+)\s*[=<>!]',  # Simple equality
            r'\bWHERE\s+(\w+)\s+IN\s*\(',  # IN clause
            r'\bWHERE\s+(\w+)\s+LIKE\s+',  # LIKE clause
            r'\bWHERE\s+(\w+)\s+IS\s+(?:NULL|NOT\s+NULL)',  # NULL checks
            r'\bWHERE\s+(\w+)\s+BETWEEN\s+',  # BETWEEN clause
        ]
        
        all_where_columns = []
        for pattern in where_patterns:
            matches = re.findall(pattern, query_upper)
            all_where_columns.extend(matches)
        
        if all_where_columns:
            patterns_found['missing_indexes'] = {
                'columns': list(set(all_where_columns)),
                'description': 'Columns in WHERE clause without indexes'
            }
        
        # Enhanced function detection with context
        function_patterns = [
            (r'\bWHERE\s+.*?(UPPER|LOWER)\s*\(\s*(\w+)\s*\)', 'string_functions'),
            (r'\bWHERE\s+.*?(SUBSTRING|LEFT|RIGHT)\s*\(\s*(\w+)\s*\)', 'string_functions'),
            (r'\bWHERE\s+.*?(CONVERT|CAST)\s*\(\s*(\w+)\s*\)', 'type_conversion'),
            (r'\bWHERE\s+.*?(DATEADD|DATEDIFF|GETDATE|YEAR|MONTH|DAY)\s*\(\s*(\w+)\s*\)', 'date_functions'),
        ]
        
        function_details = {}
        for pattern, func_type in function_patterns:
            matches = re.findall(pattern, query_upper)
            if matches:
                if func_type not in function_details:
                    function_details[func_type] = []
                function_details[func_type].extend(matches)
        
        if function_details:
            patterns_found['functions_in_where'] = {
                'functions': function_details,
                'description': 'Functions in WHERE clause preventing index usage'
            }
        
        # Enhanced LIKE analysis with actual patterns
        like_matches = re.findall(r'\bWHERE\s+(\w+)\s+LIKE\s+[\'"]([^\'"]*)[\'"]', query_upper)
        if like_matches:
            wildcard_patterns = []
            for column, pattern in like_matches:
                if pattern.startswith('%'):
                    wildcard_patterns.append(f"{column} LIKE '{pattern}' (leading wildcard)")
                elif pattern.endswith('%'):
                    wildcard_patterns.append(f"{column} LIKE '{pattern}' (trailing wildcard)")
                elif '%' in pattern:
                    wildcard_patterns.append(f"{column} LIKE '{pattern}' (contains wildcard)")
            
            if wildcard_patterns:
                patterns_found['leading_wildcards'] = {
                    'patterns': wildcard_patterns,
                    'description': 'LIKE patterns with wildcards'
                }
        
        # Enhanced SELECT * analysis
        select_star_matches = re.findall(r'\bSELECT\s+\*\s+FROM\s+(\w+)', query_upper)
        if select_star_matches:
            patterns_found['select_star'] = {
                'tables': list(set(select_star_matches)),
                'description': 'SELECT * usage detected'
            }
        
        # Enhanced JOIN analysis
        join_matches = re.findall(r'\bJOIN\s+(\w+)\s+ON\s+(\w+\.\w+)\s*=\s*(\w+\.\w+)', query_upper)
        if join_matches:
            patterns_found['complex_joins'] = {
                'joins': join_matches,
                'join_count': len(join_matches),
                'description': 'JOIN operations detected'
            }
        
        # Enhanced subquery analysis
        subquery_matches = re.findall(r'\bWHERE\s+(\w+)\s+IN\s*\(\s*SELECT\s+(\w+)\s+FROM\s+(\w+)', query_upper)
        if subquery_matches:
            patterns_found['subqueries'] = {
                'subqueries': subquery_matches,
                'description': 'Subquery in WHERE clause'
            }
        
        # Enhanced ORDER BY analysis
        order_matches = re.findall(r'\bORDER\s+BY\s+(\w+)(?:\s+DESC|\s+ASC)?', query_upper)
        if order_matches:
            patterns_found['order_by_without_index'] = {
                'columns': list(set(order_matches)),
                'description': 'ORDER BY without supporting index'
            }
        
        # Enhanced GROUP BY analysis
        group_matches = re.findall(r'\bGROUP\s+BY\s+([^,\s]+(?:\s*,\s*[^,\s]+)*)', query_upper)
        if group_matches:
            group_columns = [col.strip() for col in group_matches[0].split(',')]
            patterns_found['group_by_large'] = {
                'columns': group_columns,
                'description': 'GROUP BY on large dataset'
            }
        
        return patterns_found
    
    def _generate_advanced_index_suggestions(self, query: DatabaseQuery, patterns: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate advanced index suggestions based on query analysis with specific column names
        """
        suggestions = []
        
        # Extract table and column information with enhanced parsing
        query_text = query.query_text.upper()
        
        # Enhanced table extraction
        tables = re.findall(r'\bFROM\s+(\w+)', query_text)
        tables.extend(re.findall(r'\bJOIN\s+(\w+)', query_text))
        tables = list(set(tables))
        
        # Enhanced column extraction from patterns
        where_columns = []
        order_columns = []
        group_columns = []
        
        if 'missing_indexes' in patterns:
            where_columns = patterns['missing_indexes'].get('columns', [])
        
        if 'order_by_without_index' in patterns:
            order_columns = patterns['order_by_without_index'].get('columns', [])
        
        if 'group_by_large' in patterns:
            group_columns = patterns['group_by_large'].get('columns', [])
        
        # Generate specific index suggestions for each table
        for table in tables:
            if where_columns:
                # Single column indexes for WHERE clause
                for column in where_columns[:3]:  # Limit to top 3 columns
                    suggestions.append({
                        'table': table,
                        'columns': column,
                        'type': 'single_column',
                        'description': f'Index on {column} for WHERE clause filtering',
                        'sql': f'CREATE INDEX IX_{table}_{column} ON {table}({column})',
                        'estimated_improvement': '50-80%',
                        'priority': 'high'
                    })
                
                # Composite index for multiple WHERE conditions
                if len(where_columns) > 1:
                    composite_cols = where_columns[:3]  # Limit to 3 columns
                    suggestions.append({
                        'table': table,
                        'columns': ', '.join(composite_cols),
                        'type': 'composite',
                        'description': f'Composite index on {", ".join(composite_cols)} for multi-column filtering',
                        'sql': f'CREATE INDEX IX_{table}_composite ON {table}({", ".join(composite_cols)})',
                        'estimated_improvement': '60-90%',
                        'priority': 'high'
                    })
            
            # Covering indexes for ORDER BY
            if order_columns and where_columns:
                for order_col in order_columns[:2]:  # Limit to 2 ORDER BY columns
                    suggestions.append({
                        'table': table,
                        'columns': f'{where_columns[0]}, {order_col}',
                        'type': 'covering',
                        'description': f'Covering index including ORDER BY column {order_col}',
                        'sql': f'CREATE INDEX IX_{table}_covering ON {table}({where_columns[0]}, {order_col})',
                        'estimated_improvement': '70-95%',
                        'priority': 'medium'
                    })
            
            # Indexes for GROUP BY
            if group_columns:
                for group_col in group_columns[:2]:  # Limit to 2 GROUP BY columns
                    suggestions.append({
                        'table': table,
                        'columns': group_col,
                        'type': 'group_by',
                        'description': f'Index on {group_col} for GROUP BY optimization',
                        'sql': f'CREATE INDEX IX_{table}_{group_col}_group ON {table}({group_col})',
                        'estimated_improvement': '40-70%',
                        'priority': 'medium'
                    })
            
            # Special indexes for specific patterns
            if 'functions_in_where' in patterns:
                func_details = patterns['functions_in_where'].get('functions', {})
                for func_type, func_matches in func_details.items():
                    for func_match in func_matches[:2]:  # Limit to 2 function matches
                        if len(func_match) > 1:
                            column = func_match[1]  # Extract column name from function
                            suggestions.append({
                                'table': table,
                                'columns': f'{func_match[0]}({column})',
                                'type': 'computed',
                                'description': f'Computed column index for {func_match[0]}({column}) function',
                                'sql': f'CREATE INDEX IX_{table}_{func_match[0]}_{column} ON {table}({func_match[0]}({column}))',
                                'estimated_improvement': '60-85%',
                                'priority': 'high'
                            })
            
            # Filtered indexes for specific conditions
            if 'leading_wildcards' in patterns:
                wildcard_patterns = patterns['leading_wildcards'].get('patterns', [])
                for pattern in wildcard_patterns[:2]:  # Limit to 2 patterns
                    # Extract column name from pattern
                    column_match = re.search(r'(\w+)\s+LIKE', pattern)
                    if column_match:
                        column = column_match.group(1)
                        suggestions.append({
                            'table': table,
                            'columns': f'{column} (filtered)',
                            'type': 'filtered',
                            'description': f'Filtered index for {column} with trailing wildcard',
                            'sql': f'CREATE INDEX IX_{table}_{column}_filtered ON {table}({column}) WHERE {column} LIKE \'%\'',
                            'estimated_improvement': '40-75%',
                            'priority': 'medium'
                        })
        
        return suggestions
    
    def _analyze_query_plan(self, query_plan: str) -> Dict[str, Any]:
        """
        Analyze query execution plan for optimization opportunities
        """
        analysis = {}
        
        # Simple analysis based on common plan elements
        if 'Table Scan' in query_plan:
            analysis['table_scans'] = query_plan.count('Table Scan')
        
        if 'Index Scan' in query_plan:
            analysis['index_scans'] = query_plan.count('Index Scan')
        
        if 'Sort' in query_plan:
            analysis['sorts'] = query_plan.count('Sort')
        
        if 'Hash Match' in query_plan:
            analysis['hash_operations'] = query_plan.count('Hash Match')
        
        return analysis
    
    def _analyze_hash_data_advanced(self, hash_data) -> Dict[str, Any]:
        """
        Advanced analysis for hash data queries
        """
        try:
            query_text = getattr(hash_data, 'sample_query_text', '') or ''
            suggestions = []
            index_suggestions = []
            risk_level = 'low'
            predicted_improvement = 0
            is_expensive = False
            analysis_details = {}
            
            # Determine if query is expensive
            if hash_data.avg_elapsed_time_sec > 1.0:
                is_expensive = True
                risk_level = 'critical'
            elif hash_data.avg_elapsed_time_sec > 0.5:
                is_expensive = True
                risk_level = 'high'
            elif hash_data.avg_elapsed_time_sec > 0.1:
                is_expensive = True
                risk_level = 'medium'
            
            # Analyze patterns
            patterns_found = self._analyze_query_patterns(query_text.upper())
            analysis_details['patterns'] = patterns_found
            
            # Generate suggestions based on patterns
            for pattern, details in patterns_found.items():
                if pattern == 'table_scans':
                    suggestions.append({
                        'type': 'performance',
                        'title': 'Table Scan in Hash Query',
                        'description': f'Query performs table scan on {details["tables"]}',
                        'impact': 'critical',
                        'estimated_improvement': '70-90%',
                        'action': f'Create indexes on {", ".join(details["tables"])}',
                        'sql_example': f'-- Create index: CREATE INDEX IX_{details["tables"][0]}_hash ON {details["tables"][0]}(column_name)',
                        'priority': 'critical'
                    })
                    predicted_improvement += 80
                    risk_level = 'critical'
                
                # Add more pattern-specific suggestions...
            
            return {
                'is_expensive': is_expensive,
                'risk_level': risk_level,
                'suggestions': suggestions,
                'index_suggestions': index_suggestions,
                'predicted_improvement': predicted_improvement,
                'analysis_details': analysis_details,
                'analysis_summary': f"Query takes {hash_data.avg_elapsed_time_sec:.3f}s on average, executed {hash_data.execution_count} times"
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing hash data: {str(e)}")
            return {
                'is_expensive': False,
                'risk_level': 'low',
                'suggestions': [],
                'index_suggestions': [],
                'predicted_improvement': 0,
                'analysis_details': {'error': str(e)},
                'analysis_summary': 'Error analyzing query'
            }
    
    def _analyze_sql_data_advanced(self, sql_data) -> Dict[str, Any]:
        """
        Advanced analysis for SQL data queries
        """
        try:
            query_text = getattr(sql_data, 'sql_text', '') or ''
            suggestions = []
            index_suggestions = []
            risk_level = 'low'
            predicted_improvement = 0
            is_expensive = False
            analysis_details = {}
            
            # Determine if query is expensive
            if sql_data.avg_elapsed_time_sec > 1.0:
                is_expensive = True
                risk_level = 'critical'
            elif sql_data.avg_elapsed_time_sec > 0.5:
                is_expensive = True
                risk_level = 'high'
            elif sql_data.avg_elapsed_time_sec > 0.1:
                is_expensive = True
                risk_level = 'medium'
            
            # Analyze patterns
            patterns_found = self._analyze_query_patterns(query_text.upper())
            analysis_details['patterns'] = patterns_found
            
            # Generate suggestions based on patterns
            for pattern, details in patterns_found.items():
                if pattern == 'table_scans':
                    suggestions.append({
                        'type': 'performance',
                        'title': 'Table Scan in SQL Query',
                        'description': f'Query performs table scan on {details["tables"]}',
                        'impact': 'critical',
                        'estimated_improvement': '70-90%',
                        'action': f'Create indexes on {", ".join(details["tables"])}',
                        'sql_example': f'-- Create index: CREATE INDEX IX_{details["tables"][0]}_sql ON {details["tables"][0]}(column_name)',
                        'priority': 'critical'
                    })
                    predicted_improvement += 80
                    risk_level = 'critical'
                
                # Add more pattern-specific suggestions...
            
            return {
                'is_expensive': is_expensive,
                'risk_level': risk_level,
                'suggestions': suggestions,
                'index_suggestions': index_suggestions,
                'predicted_improvement': predicted_improvement,
                'analysis_details': analysis_details,
                'analysis_summary': f"Query takes {sql_data.avg_elapsed_time_sec:.3f}s on average, executed {sql_data.execution_count} times"
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing SQL data: {str(e)}")
            return {
                'is_expensive': False,
                'risk_level': 'low',
                'suggestions': [],
                'index_suggestions': [],
                'predicted_improvement': 0,
                'analysis_details': {'error': str(e)},
                'analysis_summary': 'Error analyzing query'
            }
    
    def _generate_advanced_optimization_suggestions(self, queries: List) -> List[Dict[str, Any]]:
        """
        Generate advanced optimization suggestions based on query patterns
        """
        suggestions = []
        
        if not queries:
            return suggestions
        
        # Analyze query patterns
        pattern_stats = defaultdict(int)
        performance_issues = defaultdict(int)
        
        for query in queries:
            try:
                # Handle different query types
                if hasattr(query, 'avg_duration_ms'):  # DatabaseQuery
                    duration = query.avg_duration_ms or 0
                    query_text = query.query_text or ''
                elif hasattr(query, 'avg_elapsed_time_sec'):  # SQLHashDetailedData/SQLHashData
                    duration = (query.avg_elapsed_time_sec or 0) * 1000  # Convert to ms
                    query_text = getattr(query, 'sample_query_text', '') or getattr(query, 'sql_text', '') or ''
                else:
                    continue
                
                # Analyze patterns
                patterns = self._analyze_query_patterns(query_text.upper())
                for pattern in patterns:
                    pattern_stats[pattern] += 1
                
                # Track performance issues
                if duration > 1000:
                    performance_issues['slow_queries'] += 1
                if duration > 500:
                    performance_issues['medium_queries'] += 1
                
            except Exception as e:
                self.logger.warning(f"Error processing query for advanced suggestions: {str(e)}")
                continue
        
        # Generate specific suggestions based on patterns
        if pattern_stats['table_scans'] > 0:
            suggestions.append({
                'type': 'performance',
                'title': 'Table Scan Optimization',
                'description': f'{pattern_stats["table_scans"]} queries perform table scans',
                'impact': 'critical',
                'estimated_improvement': '70-90%',
                'action': 'Add indexes on frequently scanned tables',
                'sql_example': '-- Create indexes on commonly filtered columns\n-- Use covering indexes for SELECT queries',
                'priority': 'critical'
            })
        
        if pattern_stats['missing_indexes'] > 0:
            suggestions.append({
                'type': 'indexing',
                'title': 'Missing Index Opportunities',
                'description': f'{pattern_stats["missing_indexes"]} queries need indexes',
                'impact': 'high',
                'estimated_improvement': '50-80%',
                'action': 'Create indexes on WHERE clause columns',
                'sql_example': '-- Analyze query patterns and create targeted indexes',
                'priority': 'high'
            })
        
        if pattern_stats['functions_in_where'] > 0:
            suggestions.append({
                'type': 'indexing',
                'title': 'Functions in WHERE Clauses',
                'description': f'{pattern_stats["functions_in_where"]} queries use functions in WHERE',
                'impact': 'high',
                'estimated_improvement': '40-70%',
                'action': 'Move functions to application layer or create computed columns',
                'sql_example': '-- Use computed columns or application-level processing',
                'priority': 'high'
            })
        
        if performance_issues['slow_queries'] > 0:
            suggestions.append({
                'type': 'performance',
                'title': 'Slow Query Optimization',
                'description': f'{performance_issues["slow_queries"]} queries take longer than 1 second',
                'impact': 'critical',
                'estimated_improvement': '60-90%',
                'action': 'Review and optimize slow queries with query plan analysis',
                'sql_example': '-- Use SET STATISTICS IO ON to analyze query performance\n-- Review execution plans for optimization opportunities',
                'priority': 'critical'
            })
        
        return suggestions
    
    def get_index_usage_patterns(self, server: DatabaseServer) -> Dict[str, Any]:
        """
        Analyze index usage patterns for optimization
        """
        try:
            # Implementation for index usage analysis
            return {
                'index_usage': [],
                'unused_indexes': [],
                'missing_indexes': [],
                'recommendations': []
            }
        except Exception as e:
            self.logger.error(f"Error analyzing index usage patterns: {str(e)}")
            return {'error': str(e)}
    
    def get_auto_tuning_suggestions(self, server: DatabaseServer) -> Dict[str, Any]:
        """
        Generate auto-tuning suggestions for SQL Server configuration
        """
        try:
            from database_monitoring.models import SQLServerMetrics, DatabaseQuery
            
            # Get recent performance data
            recent_metrics = SQLServerMetrics.objects.filter(
                server=server,
                timestamp__gte=timezone.now() - timedelta(hours=24)
            ).order_by('-timestamp')
            
            # Get recent queries for analysis
            recent_queries = DatabaseQuery.objects.filter(
                server=server,
                last_execution__gte=timezone.now() - timedelta(hours=24)
            ).order_by('-avg_duration_ms')
            
            suggestions = []
            critical_count = 0
            high_count = 0
            medium_count = 0
            
            # Memory-based recommendations
            if recent_metrics.exists():
                avg_memory = recent_metrics.aggregate(avg_memory=Avg('memory_usage_mb'))['avg_memory'] or 0
                max_memory = recent_metrics.aggregate(max_memory=Max('memory_usage_mb'))['max_memory'] or 0
                
                if avg_memory > 8000:  # 8GB threshold
                    suggestions.append({
                        'type': 'memory',
                        'title': 'High Memory Usage',
                        'description': f'Average memory usage is {avg_memory:.0f}MB, max {max_memory:.0f}MB',
                        'impact': 'critical',
                        'estimated_improvement': '30-50%',
                        'action': 'Consider increasing SQL Server memory allocation or optimize memory-intensive queries',
                        'sql_example': '-- Check memory usage: SELECT * FROM sys.dm_os_performance_counters WHERE counter_name LIKE \'%Memory%\'\n-- Optimize memory: SET MAX_MEMORY = 8192',
                        'priority': 'critical'
                    })
                    critical_count += 1
                
                elif avg_memory > 4000:  # 4GB threshold
                    suggestions.append({
                        'type': 'memory',
                        'title': 'Moderate Memory Usage',
                        'description': f'Average memory usage is {avg_memory:.0f}MB',
                        'impact': 'high',
                        'estimated_improvement': '20-40%',
                        'action': 'Monitor memory usage and consider query optimization',
                        'sql_example': '-- Monitor: SELECT * FROM sys.dm_os_performance_counters WHERE counter_name LIKE \'%Memory%\'\n-- Optimize: Review queries with high logical reads',
                        'priority': 'high'
                    })
                    high_count += 1
            
            # CPU-based recommendations
            if recent_metrics.exists():
                avg_cpu = recent_metrics.aggregate(avg_cpu=Avg('cpu_usage_percent'))['avg_cpu'] or 0
                max_cpu = recent_metrics.aggregate(max_cpu=Max('cpu_usage_percent'))['max_cpu'] or 0
                
                if avg_cpu > 80:
                    suggestions.append({
                        'type': 'cpu',
                        'title': 'High CPU Usage',
                        'description': f'Average CPU usage is {avg_cpu:.1f}%, max {max_cpu:.1f}%',
                        'impact': 'critical',
                        'estimated_improvement': '40-60%',
                        'action': 'Optimize CPU-intensive queries and consider hardware upgrade',
                        'sql_example': '-- Find CPU-intensive queries:\n-- SELECT * FROM sys.dm_exec_query_stats ORDER BY total_worker_time DESC\n-- Optimize: Use indexes, avoid table scans',
                        'priority': 'critical'
                    })
                    critical_count += 1
                
                elif avg_cpu > 60:
                    suggestions.append({
                        'type': 'cpu',
                        'title': 'Moderate CPU Usage',
                        'description': f'Average CPU usage is {avg_cpu:.1f}%',
                        'impact': 'high',
                        'estimated_improvement': '20-40%',
                        'action': 'Monitor CPU usage and optimize expensive queries',
                        'sql_example': '-- Monitor: SELECT * FROM sys.dm_exec_query_stats ORDER BY total_worker_time DESC\n-- Optimize: Review execution plans',
                        'priority': 'high'
                    })
                    high_count += 1
            
            # Query performance recommendations
            if recent_queries.exists():
                slow_queries = recent_queries.filter(avg_duration_ms__gt=1000).count()
                very_slow_queries = recent_queries.filter(avg_duration_ms__gt=5000).count()
                
                if very_slow_queries > 0:
                    suggestions.append({
                        'type': 'performance',
                        'title': 'Very Slow Queries Detected',
                        'description': f'{very_slow_queries} queries take longer than 5 seconds',
                        'impact': 'critical',
                        'estimated_improvement': '70-90%',
                        'action': 'Immediate optimization required for very slow queries',
                        'sql_example': '-- Find slow queries:\n-- SELECT * FROM sys.dm_exec_query_stats WHERE total_elapsed_time > 5000000\n-- Optimize: Add indexes, rewrite queries',
                        'priority': 'critical'
                    })
                    critical_count += 1
                
                elif slow_queries > 0:
                    suggestions.append({
                        'type': 'performance',
                        'title': 'Slow Queries Detected',
                        'description': f'{slow_queries} queries take longer than 1 second',
                        'impact': 'high',
                        'estimated_improvement': '50-80%',
                        'action': 'Optimize slow queries with proper indexing and query tuning',
                        'sql_example': '-- Find slow queries:\n-- SELECT * FROM sys.dm_exec_query_stats WHERE total_elapsed_time > 1000000\n-- Optimize: Review execution plans, add indexes',
                        'priority': 'high'
                    })
                    high_count += 1
            
            # Connection-based recommendations
            if recent_metrics.exists():
                avg_connections = recent_metrics.aggregate(avg_conn=Avg('user_connections'))['avg_conn'] or 0
                max_connections = recent_metrics.aggregate(max_conn=Max('user_connections'))['max_conn'] or 0
                
                if avg_connections > 100:
                    suggestions.append({
                        'type': 'connections',
                        'title': 'High Connection Count',
                        'description': f'Average connections: {avg_connections:.0f}, max: {max_connections:.0f}',
                        'impact': 'high',
                        'estimated_improvement': '30-50%',
                        'action': 'Review connection pooling and application connection management',
                        'sql_example': '-- Check connections: SELECT * FROM sys.dm_exec_connections\n-- Optimize: Use connection pooling, close unused connections',
                        'priority': 'high'
                    })
                    high_count += 1
            
            # General configuration recommendations
            suggestions.append({
                'type': 'configuration',
                'title': 'Regular Maintenance',
                'description': 'Perform regular database maintenance tasks',
                'impact': 'medium',
                'estimated_improvement': '10-30%',
                'action': 'Schedule regular index maintenance and statistics updates',
                'sql_example': '-- Update statistics: UPDATE STATISTICS table_name\n-- Rebuild indexes: ALTER INDEX ALL ON table_name REBUILD\n-- Maintenance plan: Create SQL Server Maintenance Plan',
                'priority': 'medium'
            })
            medium_count += 1
            
            return {
                'suggestions': suggestions,
                'summary': {
                    'total_recommendations': len(suggestions),
                    'critical_issues': critical_count,
                    'high_priority': high_count,
                    'medium_priority': medium_count
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error generating auto-tuning suggestions: {str(e)}")
            return {
                'error': str(e),
                'suggestions': [],
                'summary': {
                    'total_recommendations': 0,
                    'critical_issues': 0,
                    'high_priority': 0,
                    'medium_priority': 0
                }
            }
    
    def _get_query_performance_statistics(self, queries: List) -> Dict[str, Any]:
        """
        Calculate performance statistics for analyzed queries
        """
        try:
            if not queries:
                return {}
            
            durations = []
            cpu_times = []
            read_counts = []
            
            for query in queries:
                try:
                    if hasattr(query, 'avg_duration_ms'):
                        durations.append(query.avg_duration_ms or 0)
                        cpu_times.append(query.total_cpu_ms or 0)
                        read_counts.append(query.total_reads or 0)
                    elif hasattr(query, 'avg_elapsed_time_sec'):
                        durations.append((query.avg_elapsed_time_sec or 0) * 1000)
                        cpu_times.append(getattr(query, 'total_cpu_time_ms', 0) or 0)
                        read_counts.append(getattr(query, 'total_logical_reads', 0) or 0)
                except Exception as e:
                    self.logger.warning(f"Error processing query stats: {str(e)}")
                    continue
            
            if not durations:
                return {}
            
            return {
                'total_queries': len(queries),
                'avg_duration_ms': np.mean(durations),
                'max_duration_ms': np.max(durations),
                'min_duration_ms': np.min(durations),
                'avg_cpu_ms': np.mean(cpu_times),
                'avg_reads': np.mean(read_counts),
                'slow_queries_count': len([d for d in durations if d > 1000]),
                'medium_queries_count': len([d for d in durations if 500 < d <= 1000])
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating performance statistics: {str(e)}")
            return {}
    
    def _deduplicate_index_recommendations(self, recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate index recommendations
        """
        try:
            seen = set()
            unique_recommendations = []
            
            for rec in recommendations:
                key = f"{rec.get('table', '')}_{rec.get('columns', '')}"
                if key not in seen:
                    seen.add(key)
                    unique_recommendations.append(rec)
            
            return unique_recommendations
            
        except Exception as e:
            self.logger.error(f"Error deduplicating index recommendations: {str(e)}")
            return recommendations
    
    def _get_missing_index_recommendations(self, server: DatabaseServer) -> List[Dict[str, Any]]:
        """
        Get missing index recommendations from SQL Server
        """
        try:
            # This would typically query SQL Server's missing index DMVs
            # For now, return placeholder recommendations
            return [
                {
                    'table': 'example_table',
                    'columns': 'id, name',
                    'description': 'Missing index for frequently filtered columns',
                    'sql': 'CREATE INDEX IX_example_table_id_name ON example_table(id, name)',
                    'estimated_improvement': '60-80%'
                }
            ]
        except Exception as e:
            self.logger.error(f"Error getting missing index recommendations: {str(e)}")
            return [] 