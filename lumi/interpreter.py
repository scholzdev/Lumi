# interpreter.py - Simple lumi interpreter
from .ast_nodes import *
import os

def load_module(module_name, search_paths=None):
    """Load and parse a lumi module, returning its environment."""
    if search_paths is None:
        search_paths = ['.', './lumi/prelude', 'lumi/prelude', './lumi', 'lumi']  # Extended search paths
    
    # Check if it's a directory import (like "Prelude")
    for path in search_paths:
        potential_dir = os.path.join(path, module_name.lower())
        # Also try the exact case and common variations
        possible_dirs = [
            os.path.join(path, module_name.lower()),  # prelude
            os.path.join(path, module_name),          # Prelude
            os.path.join(path, module_name.upper())   # PRELUDE
        ]
        
        for potential_dir in possible_dirs:
            if os.path.isdir(potential_dir):
                # Directory found - import all .lumi files in it
                combined_env = {}
                
                for filename in os.listdir(potential_dir):
                    if filename.endswith('.lumi'):
                        module_file = os.path.join(potential_dir, filename)
                        try:
                            # Parse and evaluate each file
                            from .lark_parser import parse_lumi_file
                            module_ast = parse_lumi_file(module_file)
                            module_env = {}
                            
                            # Evaluate the module to get its functions
                            eval_ast(module_ast, module_env)
                            
                            # Merge exported functions into combined environment
                            if module_ast.module_decl and module_ast.module_decl.exports:
                                for export_name in module_ast.module_decl.exports:
                                    if export_name in module_env:
                                        combined_env[export_name] = module_env[export_name]
                            else:
                                # If no explicit exports, add all functions (except private ones)
                                for k, v in module_env.items():
                                    if not k.startswith('_'):
                                        combined_env[k] = v
                        
                        except Exception as e:
                            # Silently continue on errors
                            continue
                
                if combined_env:
                    return combined_env
                else:
                    raise ImportError(f"No valid modules found in directory '{potential_dir}'")
    
    # Try to find a single module file
    module_file = None
    for path in search_paths:
        potential_file = os.path.join(path, f"{module_name.lower()}.lumi")
        if os.path.exists(potential_file):
            module_file = potential_file
            break
    
    if module_file is None:
        raise ImportError(f"Module '{module_name}' not found in search paths: {search_paths}")
    
    # Parse and evaluate the module
    from .lark_parser import parse_lumi_file
    module_ast = parse_lumi_file(module_file)
    module_env = {}
    module_env['True'] = True
    module_env['False'] = False
    
    # Evaluate the module to get its functions
    eval_ast(module_ast, module_env)
    
    # Return only the exported functions if module has exports
    if module_ast.module_decl and module_ast.module_decl.exports:
        exported_env = {}
        for export_name in module_ast.module_decl.exports:
            if export_name in module_env:
                exported_env[export_name] = module_env[export_name]
        return exported_env
    else:
        # If no explicit exports, return all functions (except private ones starting with _)
        return {k: v for k, v in module_env.items() if not k.startswith('_')}

def eval_ast(node, env=None):
    if env is None:
        env = {}

    if isinstance(node, Int):
        return node.value
    
    if isinstance(node, Bool):
        return node.value
    
    if isinstance(node, Char):
        return node.value
    
    if isinstance(node, Var):
        if node.name in env:
            return env[node.name]
        else:
            raise NameError(f"Variable '{node.name}' not found")

    if isinstance(node, Program):
        # Handle module system and imports
        
        # Process imports first - now with proper module loading
        for import_stmt in node.imports:
            try:
                module_env = load_module(import_stmt.module_name)
                # Import all exported functions into current environment
                env.update(module_env)
            except ImportError as e:
                print(f"Warning: {e}")
                # Continue execution even if import fails
            except Exception as e:
                print(f"Error loading {import_stmt.module_name}: {e}")
                # Continue execution even if import fails
        
        # First pass: collect all function definitions, type signatures, and traits
        func_defs_by_name = {}
        type_sigs_by_name = {}
        traits = {}
        trait_impls = {}
        non_func_items = []
        
        for item in node.items:
            if isinstance(item, FuncDef):
                if item.name not in func_defs_by_name:
                    func_defs_by_name[item.name] = []
                func_defs_by_name[item.name].append(item)
            elif isinstance(item, TypeSig):
                # Store type signatures
                type_sigs_by_name[item.name] = item.type_expr
            elif isinstance(item, DataDecl):
                # Register constructors as functions
                for constructor in item.constructors:
                    # Create constructor function
                    num_fields = len(constructor.fields)
                    if num_fields == 0:
                        # Nullary constructor: Just a constant value
                        env[constructor.name] = (constructor.name,)
                    else:
                        # N-ary constructor: Create a curried function
                        def make_constructor(ctor_name, n_fields):
                            def constructor_func(*args):
                                if len(args) < n_fields:
                                    # Partial application
                                    def partial(*more_args):
                                        return constructor_func(*(args + more_args))
                                    return partial
                                else:
                                    # Full application: return tagged tuple
                                    return (ctor_name, *args[:n_fields])
                            return constructor_func
                        env[constructor.name] = make_constructor(constructor.name, num_fields)
            elif isinstance(item, TraitDecl):
                # Store trait declarations
                traits[item.name] = item
            elif isinstance(item, TraitImpl):
                # Store trait implementations
                key = (item.trait_name, item.type_name)
                trait_impls[key] = item
                # Add trait methods to function definitions
                for method in item.methods:
                    # Prefix method name with type to avoid conflicts
                    qualified_name = f"{item.type_name}_{method.name}"
                    if qualified_name not in func_defs_by_name:
                        func_defs_by_name[qualified_name] = []
                    func_defs_by_name[qualified_name].append(method)
                    # Also add without prefix for direct access
                    if method.name not in func_defs_by_name:
                        func_defs_by_name[method.name] = []
                    func_defs_by_name[method.name].append(method)
            else:
                non_func_items.append(item)
        
        # Store traits and type signatures in environment
        env['_traits'] = traits
        env['_trait_impls'] = trait_impls
        env['_type_sigs'] = type_sigs_by_name
        
        # Create combined functions for each name
        for func_name, func_defs in func_defs_by_name.items():
            # Special case: if it's a single definition with no patterns and body is Lambda, evaluate it
            if len(func_defs) == 1 and len(func_defs[0].patterns) == 0 and isinstance(func_defs[0].body, Lambda):
                env[func_name] = eval_ast(func_defs[0].body, env)
            else:
                combined_func = create_combined_function(func_defs, env)
                env[func_name] = combined_func
        
        # Second pass: evaluate non-function items (expressions)
        results = []
        for item in non_func_items:
            result = eval_ast(item, env)
            if result is not None:
                results.append(result)
        
        # Special handling for Main module: automatically call main function
        if (node.module_decl and 
            node.module_decl.name == "Main" and 
            "main" in env and 
            callable(env["main"])):
            main_result = env["main"](0)  # Pass dummy argument
            return main_result
        
        # Return all results or the last one
        return results if len(results) > 1 else (results[0] if results else None)

    if isinstance(node, FuncDef):
        # This shouldn't be called directly, but just in case
        return create_function_from_def(node, env)

    if isinstance(node, Lambda):
        def func(arg_value):
            new_env = env.copy()
            new_env[node.param] = arg_value
            return eval_ast(node.body, new_env)
        return func

    if isinstance(node, App):
        # Special handling for 'type' function
        if isinstance(node.func, Var) and node.func.name == 'type':
            # Extract function name from argument
            if isinstance(node.arg, Var):
                func_name = node.arg.name
                # Look for stored type signature
                type_key = f'_type_{func_name}'
                if type_key in env:
                    return env[type_key]
                else:
                    return 'a -> b'  # Default fallback
            else:
                return 'Type error: type expects a function name'
        
        # Normal function application
        f = eval_ast(node.func, env)
        arg = eval_ast(node.arg, env)
        return f(arg)

    if isinstance(node, BinOp):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        
        if node.op == "+":
            return left + right
        elif node.op == "-":
            return left - right
        elif node.op == "*":
            return left * right
        elif node.op == "/":
            return left // right  # Integer division for now
        elif node.op == "==":
            return left == right
        elif node.op == "/=":
            return left != right
        elif node.op == "<":
            return left < right
        elif node.op == ">":
            return left > right
        elif node.op == "<=":
            return left <= right
        elif node.op == ">=":
            return left >= right
        elif node.op == "&&":
            return left and right
        elif node.op == "||":
            return left or right
        elif node.op == ":":
            # Cons operation - create a new list with left as head and right as tail
            if isinstance(right, List):
                return List(elements=[left] + right.elements)
            else:
                # If right is not a list, treat it as a single element list
                return List(elements=[left, right])
        elif node.op == "++":
            # Concatenation operation - concatenate two lists or strings
            if isinstance(left, List) and isinstance(right, List):
                # Check if both lists contain only Char objects (i.e., they're strings)
                left_is_string = all(isinstance(elem, Char) for elem in left.elements)
                right_is_string = all(isinstance(elem, Char) for elem in right.elements)
                
                if left_is_string and right_is_string:
                    # Convert char lists back to string
                    left_str = ''.join(char.value for char in left.elements)
                    right_str = ''.join(char.value for char in right.elements)
                    result_str = left_str + right_str
                    # Convert back to List of Char for consistency
                    return List(elements=[Char(value=c) for c in result_str])
                else:
                    # Regular list concatenation
                    return List(elements=left.elements + right.elements)
            elif isinstance(left, str) and isinstance(right, str):
                return left + right
            else:
                raise ValueError(f"Cannot concatenate {type(left)} and {type(right)}")
        else:
            raise ValueError(f"Unknown binary operator: {node.op}")

    if isinstance(node, Let):
        new_env = env.copy()
        val = eval_ast(node.value, env)
        new_env[node.name] = val
        return eval_ast(node.body, new_env)

    if isinstance(node, If):
        cond = eval_ast(node.condition, env)
        if cond:
            return eval_ast(node.then_branch, env)
        return eval_ast(node.else_branch, env)

    if isinstance(node, List):
        # Evaluate elements but keep as List node for type consistency
        evaluated_elements = [eval_ast(e, env) for e in node.elements]
        return List(elements=evaluated_elements)
    
    if isinstance(node, Tuple):
        # Evaluate elements but keep as Tuple node for type consistency
        evaluated_elements = [eval_ast(e, env) for e in node.elements]
        return Tuple(elements=evaluated_elements)

    if isinstance(node, StringLiteral):
        return [ord(c) for c in node.value]  # Convert to [Char]

    if isinstance(node, Cons):
        head = eval_ast(node.head, env)
        tail = eval_ast(node.tail, env)
        return [head, *tail]

    # Basic arithmetic operations
    if isinstance(node, Add):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        return left + right

    if isinstance(node, Sub):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        return left - right

    if isinstance(node, Mul):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        return left * right

    if isinstance(node, Div):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        if right == 0:
            raise ZeroDivisionError("Division by zero")
        return left // right  # Integer division

    if isinstance(node, Eq):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        return left == right

    if isinstance(node, Lt):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        return left < right

    if isinstance(node, Gt):
        left = eval_ast(node.left, env)
        right = eval_ast(node.right, env)
        return left > right

    if isinstance(node, Error):
        raise RuntimeError(node.message)

    # Pattern matching
    if isinstance(node, Match):
        expr_value = eval_ast(node.expr, env)
        for case in node.cases:
            # Check if it's a guarded case
            if isinstance(case, GuardedCase):
                match_env = match_pattern(case.pattern, expr_value, env)
                if match_env is not None:
                    # Evaluate the guard condition
                    guard_result = eval_ast(case.guard, match_env)
                    if guard_result:
                        return eval_ast(case.body, match_env)
            else:
                # Regular case without guard
                match_env = match_pattern(case.pattern, expr_value, env)
                if match_env is not None:
                    return eval_ast(case.body, match_env)
        raise RuntimeError("Non-exhaustive pattern match")

    raise TypeError(f"Unknown AST node: {type(node)}")

def create_function_from_def(func_def, env, recursive_func=None):
    """Create a curried function from a function definition with pattern matching"""
    def func(*args):
        if len(args) == len(func_def.patterns):
            # All arguments provided, evaluate the function body
            new_env = env.copy()
            
            # Match each argument against its pattern
            for pattern, value in zip(func_def.patterns, args):
                pattern_env = match_pattern(pattern, value, {})
                if pattern_env is None:
                    raise RuntimeError(f"Pattern match failed for {pattern}")
                new_env.update(pattern_env)
            
            # Add the function itself to the environment for recursion
            # Use recursive_func if provided (for combined functions), otherwise use func
            new_env[func_def.name] = recursive_func if recursive_func else func
            
            return eval_ast(func_def.body, new_env)
        
        elif len(args) < len(func_def.patterns):
            # Partial application - return a new function with remaining parameters
            remaining_patterns = func_def.patterns[len(args):]
            
            # Create new environment with already bound arguments
            new_env = env.copy()
            for pattern, value in zip(func_def.patterns[:len(args)], args):
                pattern_env = match_pattern(pattern, value, {})
                if pattern_env is None:
                    raise RuntimeError(f"Pattern match failed for {pattern}")
                new_env.update(pattern_env)
            
            # Add the recursive function to the environment for partial application
            new_env[func_def.name] = recursive_func if recursive_func else func
            
            # Return a new function that takes the remaining arguments
            # Use recursive_func for the call, not func
            if recursive_func:
                return lambda *rest_args: recursive_func(*(args + rest_args))
            else:
                return lambda *rest_args: func(*(args + rest_args))
            return create_function_from_def(remaining_func_def, new_env)
        
        else:
            raise TypeError(f"Function {func_def.name} expects {len(func_def.patterns)} arguments, got {len(args)}")
    
    return func


def create_combined_function(func_defs, env):
    """Create a function that tries multiple function definitions until one matches"""
    def combined_func(*args):
        for func_def in func_defs:
            try:
                # Try this function definition
                # Pass combined_func itself for recursion
                func = create_function_from_def(func_def, env, combined_func)
                return func(*args)
            except RuntimeError as e:
                # If pattern match fails, try the next definition
                if 'Pattern match failed' in str(e) or 'pattern' in str(e).lower():
                    continue
                raise  # Re-raise other runtime errors
        
        # If no patterns matched, raise an error
        raise RuntimeError(f"No patterns matched for function call with args: {args}")
    
    return combined_func


def match_pattern(pattern, value, env):
    """Basic pattern matching - returns extended environment if pattern matches."""
    if isinstance(pattern, PatternVar):
        new_env = env.copy()
        new_env[pattern.name] = value
        return new_env
    
    if isinstance(pattern, PatternWildcard):
        return env.copy()
    
    if isinstance(pattern, PatternLiteral):
        if pattern.value == value:
            return env.copy()
        return None
    
    if isinstance(pattern, PatternList):
        if not isinstance(value, List):
            return None
        
        # Handle empty list pattern []
        if len(pattern.elements) == 0:
            return env.copy() if len(value.elements) == 0 else None
        
        # Handle non-empty list patterns  
        if len(pattern.elements) != len(value.elements):
            return None
        
        current_env = env.copy()
        for p, v in zip(pattern.elements, value.elements):
            current_env = match_pattern(p, v, current_env)
            if current_env is None:
                return None
        return current_env
    
    if isinstance(pattern, PatternCons):
        if not isinstance(value, List) or len(value.elements) == 0:
            return None
        
        head_env = match_pattern(pattern.head, value.elements[0], env)
        if head_env is None:
            return None
        
        # Create a List object for the tail, not a Python list
        tail_list = List(elements=value.elements[1:])
        tail_env = match_pattern(pattern.tail, tail_list, head_env)
        return tail_env
    
    if isinstance(pattern, PatternTuple):
        if not isinstance(value, tuple) or len(value) != len(pattern.elements):
            return None
        
        new_env = env.copy()
        for pat, val in zip(pattern.elements, value):
            # Extract value from Token if needed
            actual_val = val
            if hasattr(val, 'value'):
                actual_val = val.value
            
            result = match_pattern(pat, actual_val, new_env)
            if result is None:
                return None
            new_env.update(result)
        return new_env

    return None


def create_char_primitives():
    """Create primitive character functions for the environment"""
    primitives = {}
    
    # Character classification functions
    def is_alpha_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return char_val.isalpha()
        return False
    
    def is_digit_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return char_val.isdigit()
        return False
    
    def is_space_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return char_val.isspace()
        return False
    
    def is_upper_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return char_val.isupper()
        return False
    
    def is_lower_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return char_val.islower()
        return False
    
    # Character conversion functions
    def to_upper_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return char_val.upper()
        return char_val
    
    def to_lower_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return char_val.lower()
        return char_val
    
    # Character/ASCII conversion
    def char_to_ord_impl(char_val):
        if isinstance(char_val, str) and len(char_val) == 1:
            return ord(char_val)
        raise ValueError(f"ord expects a single character, got: {char_val}")
    
    def char_from_ord_impl(int_val):
        if isinstance(int_val, int) and 0 <= int_val <= 1114111:  # Valid Unicode range
            return chr(int_val)
        raise ValueError(f"chr expects an integer in range 0-1114111, got: {int_val}")
    
    def intToString_impl(int_val):
        if isinstance(int_val, int):
            # Convert to string and then to List of Char for consistency with Lumi strings
            str_val = str(int_val)
            return List(elements=[Char(value=c) for c in str_val])
        raise ValueError(f"intToString expects an integer, got: {type(int_val)}")
    
    # Create single-argument functions using lambda
    primitives['isAlpha'] = lambda char: is_alpha_impl(char)
    primitives['isDigit'] = lambda char: is_digit_impl(char)
    primitives['isSpace'] = lambda char: is_space_impl(char)
    primitives['isUpper'] = lambda char: is_upper_impl(char)
    primitives['isLower'] = lambda char: is_lower_impl(char)
    primitives['toUpper'] = lambda char: to_upper_impl(char)
    primitives['toLower'] = lambda char: to_lower_impl(char)
    primitives['ord'] = lambda char: char_to_ord_impl(char)
    primitives['chr'] = lambda int_val: char_from_ord_impl(int_val)
    primitives['intToString'] = lambda int_val: intToString_impl(int_val)
    primitives['charToString'] = lambda char_val: charToString_impl(char_val)
    
    # showList - convert list to string representation
    def showList_impl(list_val):
        if isinstance(list_val, List):
            if len(list_val.elements) == 0:
                return List(elements=[Char(c) for c in "[]"])
            # Check if it's a list of Chars (string)
            if all(isinstance(elem, Char) for elem in list_val.elements):
                chars = [elem.value for elem in list_val.elements]
                result = '"' + ''.join(chars) + '"'
                return List(elements=[Char(c) for c in result])
            # List of other values
            result = "["
            for i, elem in enumerate(list_val.elements):
                if isinstance(elem, Int):
                    result += str(elem.value)
                elif isinstance(elem, Bool):
                    result += "True" if elem.value else "False"
                elif isinstance(elem, List):
                    # Recursive for nested lists
                    nested = showList_impl(elem)
                    result += ''.join([c.value for c in nested.elements])
                else:
                    result += str(elem)
                if i < len(list_val.elements) - 1:
                    result += ", "
            result += "]"
            return List(elements=[Char(c) for c in result])
        raise ValueError(f"showList expects a list, got: {type(list_val)}")
    
    primitives['showList'] = lambda list_val: showList_impl(list_val)
    
    # show - generic show function for any value
    def show_impl(value):
        if isinstance(value, Int):
            return List(elements=[Char(c) for c in str(value.value)])
        elif isinstance(value, Bool):
            result = "True" if value.value else "False"
            return List(elements=[Char(c) for c in result])
        elif isinstance(value, Char):
            return List(elements=[Char(c) for c in f"'{value.value}'"])
        elif isinstance(value, List):
            return showList_impl(value)
        elif isinstance(value, str):
            return List(elements=[Char(c) for c in value])
        else:
            return List(elements=[Char(c) for c in str(value)])
    
    primitives['show'] = lambda value: show_impl(value)
    
    return primitives


def create_list_primitives():
    """Create primitive list functions for the environment"""
    primitives = {}
    
    # List functions
    def head_impl(list_val):
        if isinstance(list_val, List) and len(list_val.elements) > 0:
            return list_val.elements[0]
        raise ValueError(f"head called on empty list")
    
    def tail_impl(list_val):
        if isinstance(list_val, List) and len(list_val.elements) > 0:
            return List(list_val.elements[1:])
        elif isinstance(list_val, List) and len(list_val.elements) == 0:
            return List([])
        raise ValueError(f"tail called on non-list: {list_val}")
    
    def null_impl(list_val):
        if isinstance(list_val, List):
            return len(list_val.elements) == 0
        return False
    
    def length_impl(list_val):
        if isinstance(list_val, List):
            return len(list_val.elements)
        return 0
    
    # IO function
    def putStr_impl(str_val):
        if isinstance(str_val, List):
            # Convert List of Char to string
            result = ''.join(str(elem) for elem in str_val.elements)
            print(result)
            return str_val  # Return the original string
        return str_val

    # Show function - converts any value to string representation
    def show_impl(value):
        if isinstance(value, List):
            # Handle list - show as [elem1, elem2, ...]
            element_strs = []
            for elem in value.elements:
                if isinstance(elem, Tuple):
                    # Handle tuple elements
                    tuple_parts = [show_impl(part) for part in elem.elements]
                    element_strs.append(f"({','.join(tuple_parts)})")
                else:
                    element_strs.append(show_impl(elem))
            return f"[{','.join(element_strs)}]"
        elif isinstance(value, Tuple):
            # Handle tuple - show as (elem1, elem2, ...)
            element_strs = [show_impl(elem) for elem in value.elements]
            return f"({','.join(element_strs)})"
        elif isinstance(value, bool):
            return "True" if value else "False"
        elif isinstance(value, str):
            return f'"{value}"'
        elif isinstance(value, (int, float)):
            return str(value)
        else:
            return str(value)

    # Type function - returns type signature of functions by name
    def type_impl(func_name):
        # Check if type signatures are stored in environment
        if '_type_sigs' in env and func_name in env['_type_sigs']:
            type_expr = env['_type_sigs'][func_name]
            # Convert TypeArrow AST to string
            return type_expr_to_string(type_expr)
        
        # Dictionary of known function type signatures
        type_signatures = {
            'head': '[a] -> a',
            'tail': '[a] -> [a]',
            'length': '[a] -> Int',
            'null': '[a] -> Bool',
            'show': 'Show a => a -> String',
            'putStr': 'String -> IO ()',
        }
        
        if func_name in type_signatures:
            return type_signatures[func_name]
        
        # Default fallback
        return "a -> b"
    
    # Helper to convert type expression AST to string
    def type_expr_to_string(type_expr):
        from .ast_nodes import TypeArrow, TypeVar
        if isinstance(type_expr, TypeVar):
            return type_expr.name
        elif isinstance(type_expr, TypeArrow):
            left = type_expr_to_string(type_expr.left)
            right = type_expr_to_string(type_expr.right)
            # Add parentheses if left is also an arrow
            if isinstance(type_expr.left, TypeArrow):
                left = f"({left})"
            return f"{left} -> {right}"
        else:
            return str(type_expr)

    # Create single-argument functions
    primitives['head'] = lambda lst: head_impl(lst)
    primitives['tail'] = lambda lst: tail_impl(lst)
    primitives['null'] = lambda lst: null_impl(lst)
    primitives['length'] = lambda lst: length_impl(lst)
    primitives['putStr'] = lambda s: putStr_impl(s)
    primitives['show'] = lambda x: show_impl(x)
    primitives['type'] = lambda func_name: type_impl(func_name)
    
    # Store type signatures for primitive functions
    primitives['_type_head'] = '[a] -> a'
    primitives['_type_tail'] = '[a] -> [a]'
    primitives['_type_length'] = '[a] -> Int'
    primitives['_type_null'] = '[a] -> Bool'
    primitives['_type_show'] = 'Show a => a -> String'
    primitives['_type_putStr'] = 'String -> IO ()'
    primitives['type'] = lambda f: type_impl(f)
    
    return primitives

def create_primitives():
    # Create primitives
    primitives = {}
    primitives.update(create_char_primitives())
    primitives.update(create_list_primitives())
    
    # Add boolean constants
    primitives['True'] = True
    primitives['False'] = False
    
    return primitives