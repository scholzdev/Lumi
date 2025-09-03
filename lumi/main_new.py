# main.py - Lumi interpreter
from __future__ import annotations

import os
import sys

from lark_parser import parse_lumi_string, parse_lumi_file
from interpreter import eval_ast

def read_lumi_file(filename: str) -> str:
    """Read lumi script from file"""
    with open(filename, 'r') as f:
        return f.read()

def run_lumi_script(script: str, env=None):
    """Run lumi script and return result"""
    if env is None:
        env = {}
    
    ast = parse_lumi_string(script)
    result = eval_ast(ast, env)
    
    print("=== LUMI OUTPUT ===")
    if result is not None:
        if isinstance(result, list):
            for r in result:
                print(f"Result: {r}")
        else:
            print(f"Result: {result}")
    else:
        print("No result returned")
    print("=== END OUTPUT ===")
    
    return result

def run_lumi_repl():
    """Run interactive lumi REPL"""
    print("Lumi REPL - Enter 'exit' to quit")
    env = {}
    
    while True:
        try:
            user_input = input("lumi> ")
            if user_input.lower() in ['exit', 'quit']:
                break
            
            if user_input.strip():
                run_lumi_script(user_input, env)
                
        except KeyboardInterrupt:
            print("\nUse 'exit' to quit")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == '__main__':
    # Get script filename from command line or start REPL
    if len(sys.argv) > 1:
        script_filename = sys.argv[1]
        
        # Read and execute the lumi file
        try:
            script = read_lumi_file(script_filename)
            run_lumi_script(script)
        except FileNotFoundError:
            print(f"Error: File '{script_filename}' not found")
        except Exception as e:
            print(f"Error: {e}")
    else:
        # Start interactive REPL
        run_lumi_repl()
