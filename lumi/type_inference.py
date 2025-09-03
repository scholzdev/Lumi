# type_inference.py - Hindley-Milner type inference for Lumi
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Set, Optional, Union
from .ast_nodes import *

@dataclass
class TypeVar:
    """Type variable for polymorphic types"""
    name: str
    
    def __str__(self):
        return self.name

@dataclass
class TypeCon:
    """Type constructor (Int, Bool, String, etc.)"""
    name: str
    
    def __str__(self):
        return self.name

@dataclass
class TypeApp:
    """Type application (List Int, Maybe String, etc.)"""
    constructor: Type
    arg: Type
    
    def __str__(self):
        if isinstance(self.constructor, TypeCon) and self.constructor.name == "List":
            return f"[{self.arg}]"
        return f"{self.constructor} {self.arg}"

@dataclass
class FuncType:
    """Function type (a -> b)"""
    arg_type: Type
    return_type: Type
    
    def __str__(self):
        return f"{self.arg_type} -> {self.return_type}"

# Type alias
Type = Union[TypeVar, TypeCon, TypeApp, FuncType]

class TypeInference:
    def __init__(self):
        self.type_var_counter = 0
        self.substitutions: Dict[str, Type] = {}
        
    def fresh_type_var(self) -> TypeVar:
        """Generate a fresh type variable"""
        self.type_var_counter += 1
        return TypeVar(f"t{self.type_var_counter}")
    
    def apply_substitution(self, t: Type, subst: Dict[str, Type]) -> Type:
        """Apply substitution to a type"""
        if isinstance(t, TypeVar):
            return subst.get(t.name, t)
        elif isinstance(t, TypeCon):
            return t
        elif isinstance(t, TypeApp):
            return TypeApp(
                self.apply_substitution(t.constructor, subst),
                self.apply_substitution(t.arg, subst)
            )
        elif isinstance(t, FuncType):
            return FuncType(
                self.apply_substitution(t.arg_type, subst),
                self.apply_substitution(t.return_type, subst)
            )
        return t
    
    def occurs_check(self, var: str, t: Type) -> bool:
        """Check if type variable occurs in type (prevents infinite types)"""
        if isinstance(t, TypeVar):
            return t.name == var
        elif isinstance(t, TypeCon):
            return False
        elif isinstance(t, TypeApp):
            return self.occurs_check(var, t.constructor) or self.occurs_check(var, t.arg)
        elif isinstance(t, FuncType):
            return self.occurs_check(var, t.arg_type) or self.occurs_check(var, t.return_type)
        return False
    
    def unify(self, t1: Type, t2: Type) -> Dict[str, Type]:
        """Unify two types, returning substitution"""
        # Apply current substitutions
        t1 = self.apply_substitution(t1, self.substitutions)
        t2 = self.apply_substitution(t2, self.substitutions)
        
        if isinstance(t1, TypeVar):
            if isinstance(t2, TypeVar) and t1.name == t2.name:
                return {}
            elif self.occurs_check(t1.name, t2):
                raise TypeError(f"Occurs check failed: {t1} in {t2}")
            else:
                return {t1.name: t2}
                
        elif isinstance(t2, TypeVar):
            return self.unify(t2, t1)
            
        elif isinstance(t1, TypeCon) and isinstance(t2, TypeCon):
            if t1.name == t2.name:
                return {}
            else:
                raise TypeError(f"Cannot unify {t1} with {t2}")
                
        elif isinstance(t1, TypeApp) and isinstance(t2, TypeApp):
            subst1 = self.unify(t1.constructor, t2.constructor)
            subst2 = self.unify(
                self.apply_substitution(t1.arg, subst1),
                self.apply_substitution(t2.arg, subst1)
            )
            return {**subst1, **subst2}
            
        elif isinstance(t1, FuncType) and isinstance(t2, FuncType):
            subst1 = self.unify(t1.arg_type, t2.arg_type)
            subst2 = self.unify(
                self.apply_substitution(t1.return_type, subst1),
                self.apply_substitution(t2.return_type, subst1)
            )
            return {**subst1, **subst2}
            
        else:
            raise TypeError(f"Cannot unify {t1} with {t2}")
    
    def infer_type(self, node: Node, env: Dict[str, Type]) -> Type:
        """Infer the type of an AST node"""
        if isinstance(node, Int):
            return TypeCon("Int")
            
        elif isinstance(node, StringLiteral):
            return TypeCon("String")
            
        elif isinstance(node, Bool):
            return TypeCon("Bool")
            
        elif isinstance(node, Var):
            if node.name in env:
                return env[node.name]
            else:
                raise NameError(f"Undefined variable: {node.name}")
                
        elif isinstance(node, List):
            if not node.elements:
                # Empty list has type [a] for fresh type variable a
                elem_type = self.fresh_type_var()
                return TypeApp(TypeCon("List"), elem_type)
            else:
                # Infer type of first element
                first_type = self.infer_type(node.elements[0], env)
                
                # All elements must have the same type
                for elem in node.elements[1:]:
                    elem_type = self.infer_type(elem, env)
                    subst = self.unify(first_type, elem_type)
                    self.substitutions.update(subst)
                    first_type = self.apply_substitution(first_type, subst)
                
                return TypeApp(TypeCon("List"), first_type)
                
        elif isinstance(node, BinOp):
            left_type = self.infer_type(node.left, env)
            right_type = self.infer_type(node.right, env)
            
            # Built-in operator types
            if node.op in ["+", "-", "*", "/"]:
                # Numeric operations: Int -> Int -> Int
                int_type = TypeCon("Int")
                subst1 = self.unify(left_type, int_type)
                subst2 = self.unify(right_type, int_type)
                self.substitutions.update(subst1)
                self.substitutions.update(subst2)
                return int_type
                
            elif node.op in ["==", "/=", "<", ">", "<=", ">="]:
                # Comparison operations: a -> a -> Bool
                subst = self.unify(left_type, right_type)
                self.substitutions.update(subst)
                return TypeCon("Bool")
                
        elif isinstance(node, FuncDef):
            # Create fresh type variables for parameters
            param_types = []
            new_env = env.copy()
            
            for pattern in node.patterns:
                if isinstance(pattern, PatternVar):
                    param_type = self.fresh_type_var()
                    param_types.append(param_type)
                    new_env[pattern.name] = param_type
                else:
                    # For now, only handle simple variable patterns
                    param_type = self.fresh_type_var()
                    param_types.append(param_type)
            
            # Infer return type from function body
            return_type = self.infer_type(node.body, new_env)
            
            # Build function type: param1 -> param2 -> ... -> return_type
            func_type = return_type
            for param_type in reversed(param_types):
                func_type = FuncType(param_type, func_type)
            
            return func_type
            
        elif isinstance(node, FuncCall):
            func_type = self.infer_type(node.func, env)
            arg_type = self.infer_type(node.arg, env)
            
            # Function type should be: arg_type -> return_type
            return_type = self.fresh_type_var()
            expected_func_type = FuncType(arg_type, return_type)
            
            subst = self.unify(func_type, expected_func_type)
            self.substitutions.update(subst)
            
            return self.apply_substitution(return_type, subst)
            
        else:
            # Default fallback
            return self.fresh_type_var()

def infer_function_type(func_def: FuncDef) -> str:
    """Infer the type signature of a function definition"""
    inference = TypeInference()
    
    # Create initial environment with built-in types
    env = {
        'head': FuncType(TypeApp(TypeCon("List"), TypeVar("a")), TypeVar("a")),
        'tail': FuncType(TypeApp(TypeCon("List"), TypeVar("a")), TypeApp(TypeCon("List"), TypeVar("a"))),
        'length': FuncType(TypeApp(TypeCon("List"), TypeVar("a")), TypeCon("Int")),
        '+': FuncType(TypeCon("Int"), FuncType(TypeCon("Int"), TypeCon("Int"))),
        '-': FuncType(TypeCon("Int"), FuncType(TypeCon("Int"), TypeCon("Int"))),
        '*': FuncType(TypeCon("Int"), FuncType(TypeCon("Int"), TypeCon("Int"))),
        '/': FuncType(TypeCon("Int"), FuncType(TypeCon("Int"), TypeCon("Int"))),
    }
    
    try:
        inferred_type = inference.infer_type(func_def, env)
        final_type = inference.apply_substitution(inferred_type, inference.substitutions)
        return str(final_type)
    except Exception as e:
        return f"Type inference failed: {e}"
