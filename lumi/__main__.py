from .main import *

if __name__ == '__main__':
    import sys
    from .main import read_lumi_file
    from .lark_parser import parse_lumi_string
    from .interpreter import eval_ast, create_char_primitives, create_list_primitives
    
    # Get script filename from command line or start REPL
    if len(sys.argv) > 1:
        script_filename = sys.argv[1]
        
        # Read the file
        with open(script_filename) as f:
            script = f.read()
        
        # Parse and execute
        ast = parse_lumi_string(script)
        
        # Create environment with primitives
        env = {}
        env.update(create_char_primitives())
        env.update(create_list_primitives())
        
        # Add boolean constants
        env['True'] = True
        env['False'] = False
        env.update(create_list_primitives())
        
        # Add putStr function
        def putStr(s):
            if hasattr(s, 'elements'):  # List of chars
                chars = [elem.value if hasattr(elem, 'value') else str(elem) for elem in s.elements]
                print(''.join(chars))
            else:
                print(str(s))
        env['putStr'] = putStr
        
        result = eval_ast(ast, env)
        
        # eval_ast now handles calling main automatically for Main modules
        # Only print result if it's not None and not a function
        if result is not None and not callable(result):
            # Don't print if result is from main (already printed by putStr)
            pass
