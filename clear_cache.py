#!/usr/bin/env python3
import os
import shutil
import glob

def clear_cache():
    """Clear Python cache and log files"""
    
    # Python cache directories
    cache_patterns = [
        '**/__pycache__',
        '**/*.pyc',
        '**/*.pyo',
        '**/.pytest_cache',
        '**/logs',
        '**/*.log'
    ]
    
    for pattern in cache_patterns:
        for path in glob.glob(pattern, recursive=True):
            try:
                if os.path.isdir(path):
                    shutil.rmtree(path)
                    print(f"Removed directory: {path}")
                else:
                    os.remove(path)
                    print(f"Removed file: {path}")
            except Exception as e:
                print(f"Error removing {path}: {e}")

if __name__ == "__main__":
    clear_cache()
    print("Cache and logs cleared!")