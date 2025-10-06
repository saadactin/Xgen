#!/usr/bin/env python3
"""
Fix urllib3 compatibility issues across all ERP Monitor agents
Replaces deprecated 'method_whitelist' with 'allowed_methods'
"""
import os
import re

def fix_urllib3_compatibility():
    """Fix urllib3 method_whitelist deprecation in all agent files"""
    
    agent_files = [
        'agents/windows/erp_monitor_windows.py',
        'agents/linux/erp_monitor_linux.py', 
        'portable_agent/erp_monitor.py'
    ]
    
    fixes_made = 0
    
    for file_path in agent_files:
        if not os.path.exists(file_path):
            print(f"⚠️  File not found: {file_path}")
            continue
            
        print(f"🔍 Checking {file_path}...")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if the file contains method_whitelist
        if 'method_whitelist' in content:
            print(f"📝 Fixing method_whitelist in {file_path}")
            
            # Replace method_whitelist with allowed_methods
            updated_content = re.sub(
                r'method_whitelist=',
                'allowed_methods=',
                content
            )
            
            # Write back the fixed content
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(updated_content)
            
            fixes_made += 1
            print(f"✅ Fixed {file_path}")
        else:
            print(f"✅ {file_path} is already compatible")
    
    print(f"\n🎉 Compatibility check completed!")
    print(f"📊 Files fixed: {fixes_made}")
    
    if fixes_made > 0:
        print(f"\n🔄 Please restart your agents to apply the fixes")

if __name__ == "__main__":
    fix_urllib3_compatibility() 