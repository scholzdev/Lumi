# main.py - Lumi interpreter
from __future__ import annotations

import os
import sys

from .lark_parser import parse_lumi_string, parse_lumi_file
from .interpreter import eval_ast, create_char_primitives, create_list_primitives

def read_lumi_file(filename: str) -> str:
    """Read lumi script from file"""
    with open(filename) as f:
        return f.read()

if __name__ == '__main__':
    # Get script filename from command line or start REPL
    if len(sys.argv) > 1:
        script_filename = sys.argv[1]
        
        # If it's a full path, use it directly
        if os.path.isabs(script_filename) or script_filename.startswith('./'):
            with open(script_filename) as f:
                script = f.read()
        elif os.path.dirname(script_filename):
            # It's a relative path, open it directly
            with open(script_filename) as f:
                script = f.read()
        else:
            # Just a filename, open it directly
            script = read_lumi_file(script_filename)
        
        # Parse and execute
        ast = parse_lumi_string(script)
        
        # Create environment with primitives
        env = {}
        env.update(create_char_primitives())
        env.update(create_list_primitives())
        
        # Add Boolean primitives
        env['True'] = True
        env['False'] = False
        
        # Add putStr function
        def putStr(s):
            if hasattr(s, 'elements'):  # List of chars
                chars = [elem.value if hasattr(elem, 'value') else str(elem) for elem in s.elements]
                print(''.join(chars))
            else:
                print(str(s))
        env['putStr'] = putStr
        
        result = eval_ast(ast, env)
        
        # Try to run main function if it exists
        main_executed = False
        if 'main' in env:
            main_func = env['main']
            if callable(main_func):
                # Call main with a dummy argument if needed
                try:
                    main_result = main_func(0)  # Pass dummy argument
                    # Only print if result is not None and not a function
                    if main_result is not None and not callable(main_result):
                        print(main_result)
                    main_executed = True
                except TypeError:
                    # Try calling without arguments
                    main_result = main_func()
                    # Only print if result is not None and not a function
                    if main_result is not None and not callable(main_result):
                        print(main_result)
                    main_executed = True
        
        # Only print result if no main function was executed
        if not main_executed and result is not None:
            print(result)
        
    else:
        # Start interactive REPL
        print("Lumi REPL - Enter 'exit' to quit")
        
        # Load character primitives
        from .interpreter import create_char_primitives, create_list_primitives
        env = create_char_primitives()
        env.update(create_list_primitives())
        
        # Add Boolean primitives
        env['True'] = True
        env['False'] = False
        
        while True:
            try:
                user_input = input("lumi> ")
                if user_input.lower() in ['exit', 'quit']:
                    break
                
                if user_input.strip():
                    ast = parse_lumi_string(user_input)
                    result = eval_ast(ast, env)
                    if result is not None:
                        print(result)
                        
            except KeyboardInterrupt:
                print("\nUse 'exit' to quit")
            except Exception as e:
                print(f"Error: {e}")
