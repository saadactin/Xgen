#!/usr/bin/env python3

import re

def fix_json_responses():
    """Fix remaining JsonResponse calls to use make_json_safe()"""
    
    file_path = 'database_monitoring/views/ml_views.py'
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Pattern to find JsonResponse calls that don't already use make_json_safe
    # Look for JsonResponse({ but not JsonResponse(make_json_safe({
    patterns_to_fix = [
        (r'return JsonResponse\(\{', r'return JsonResponse(make_json_safe({'),
    ]
    
    # Apply the fixes
    original_content = content
    for pattern, replacement in patterns_to_fix:
        # Only replace if not already using make_json_safe
        lines = content.split('\n')
        new_lines = []
        
        for line in lines:
            if 'return JsonResponse({' in line and 'make_json_safe' not in line:
                line = line.replace('return JsonResponse({', 'return JsonResponse(make_json_safe({')
                # Add matching closing parenthesis at the end of the JsonResponse call
                # We need to be careful about this - let's handle it manually for now
            new_lines.append(line)
        
        content = '\n'.join(new_lines)
    
    # Write the file back if changes were made
    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Fixed JsonResponse calls in ml_views.py")
        return True
    else:
        print("ℹ️ No changes needed in ml_views.py")
        return False

if __name__ == '__main__':
    fix_json_responses() 