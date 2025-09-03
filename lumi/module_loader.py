# module_loader.py - Module system for lumi
import os
from .lark_parser import parse_lumi_file, parse_lumi_string
from .interpreter import eval_ast
from .ast_nodes import *

class ModuleLoader:
    def __init__(self, base_path=""):
        self.base_path = base_path
        self.loaded_modules = {}
        self.prelude_path = os.path.join(base_path, "lumi", "prelude")
    
    def load_module(self, module_name, env=None):
        """Load a lumi module and return its exported environment"""
        if env is None:
            env = {}
        
        if module_name in self.loaded_modules:
            return self.loaded_modules[module_name]
        
        # Special handling for prelude modules
        if module_name == "prelude":
            return self.load_prelude(env)
        
        # Look for module file
        module_file = self.find_module_file(module_name)
        if not module_file:
            raise ImportError(f"Module '{module_name}' not found")
        
        # Parse and evaluate module
        ast = parse_lumi_file(module_file)
        module_env = self.extract_module_exports(ast, env.copy())
        
        self.loaded_modules[module_name] = module_env
        return module_env
    
    def load_prelude(self, env=None):
        """Load all prelude modules"""
        if env is None:
            env = {}
        
        prelude_env = env.copy()
        
        # Load string.lumi
        string_file = os.path.join(self.prelude_path, "string.lumi")
        if os.path.exists(string_file):
            ast = parse_lumi_file(string_file)
            string_exports = self.extract_module_exports(ast, prelude_env)
            prelude_env.update(string_exports)
        
        # Load char.lumi
        char_file = os.path.join(self.prelude_path, "char.lumi")
        if os.path.exists(char_file):
            ast = parse_lumi_file(char_file)
            char_exports = self.extract_module_exports(ast, prelude_env)
            prelude_env.update(char_exports)
        
        # Add any other prelude modules here
        # math_file = os.path.join(self.prelude_path, "math.lumi")
        # list_file = os.path.join(self.prelude_path, "list.lumi")
        
        self.loaded_modules["prelude"] = prelude_env
        return prelude_env
    
    def find_module_file(self, module_name):
        """Find the file for a given module name"""
        # Try various locations
        possible_paths = [
            os.path.join(self.base_path, f"{module_name}.lumi"),
            os.path.join(self.base_path, "lumi", f"{module_name}.lumi"),
            os.path.join(self.prelude_path, f"{module_name}.lumi"),
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def extract_module_exports(self, ast, base_env=None):
        """Extract exported functions from a module AST"""
        if base_env is None:
            base_env = {}
        
        module_env = base_env.copy()
        
        # Handle different AST types
        if isinstance(ast, Let):
            # Single let binding
            if ast.rec:
                # For recursive functions, we need to handle them specially
                module_env[ast.name] = None
                val = eval_ast(ast.value, module_env)
                module_env[ast.name] = val
                
                # If there's a body, continue processing
                if ast.body:
                    body_exports = self.extract_module_exports(ast.body, module_env)
                    module_env.update(body_exports)
            else:
                val = eval_ast(ast.value, module_env)
                module_env[ast.name] = val
                
                if ast.body:
                    body_exports = self.extract_module_exports(ast.body, module_env)
                    module_env.update(body_exports)
        
        elif isinstance(ast, list):
            # Multiple statements
            for stmt in ast:
                stmt_exports = self.extract_module_exports(stmt, module_env)
                module_env.update(stmt_exports)
        
        # Return only the new bindings (not the base environment)
        exports = {}
        for key, value in module_env.items():
            if key not in base_env:
                exports[key] = value
        
        return exports

def load_lumi_program(filename, use_prelude=True):
    """Load and execute a lumi program with module support"""
    base_path = os.path.dirname(os.path.abspath(filename))
    loader = ModuleLoader(base_path)
    
    # Start with empty environment
    env = {}
    
    # Load prelude if requested
    if use_prelude:
        prelude_env = loader.load_prelude(env)
        env.update(prelude_env)
    
    # Parse the main file
    ast = parse_lumi_file(filename)
    
    # Handle 'use' statements at the top level
    if hasattr(ast, '__iter__'):  # Multiple statements
        processed_ast = []
        for stmt in ast:
            if isinstance(stmt, tuple) and stmt[0] == 'use':
                _, module_name = stmt
                module_env = loader.load_module(module_name, env)
                env.update(module_env)
            else:
                processed_ast.append(stmt)
        
        if len(processed_ast) == 1:
            ast = processed_ast[0]
        elif len(processed_ast) > 1:
            ast = processed_ast
    
    return ast, env
