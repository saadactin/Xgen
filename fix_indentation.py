#!/usr/bin/env python3
"""
Fix indentation error in monitoring_charts_views.py
"""

def fix_indentation():
    print("Fixing indentation error in monitoring_charts_views.py...")
    
    # Read the file
    with open('database_monitoring/views/monitoring_charts_views.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix the specific indentation issue around line 52
    # Look for the problematic line and fix it
    lines = content.split('\n')
    fixed_lines = []
    
    for i, line in enumerate(lines):
        # Fix the specific line that has indentation issue
        if 'time_threshold = timezone.now() - timezone.timedelta(hours=hours)' in line:
            # Check if this line is properly indented
            if line.strip().startswith('time_threshold'):
                # This line should be indented properly
                fixed_lines.append('    ' + line.strip())
            else:
                fixed_lines.append(line)
        else:
            fixed_lines.append(line)
    
    # Write back the fixed content
    with open('database_monitoring/views/monitoring_charts_views.py', 'w', encoding='utf-8') as f:
        f.write('\n'.join(fixed_lines))
    
    print("✅ Indentation error fixed!")

if __name__ == "__main__":
    fix_indentation() 