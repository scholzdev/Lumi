from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass
class Node:
    pass

@dataclass
class Int(Node):
    value: int

@dataclass
class Bool(Node):
    value: bool

@dataclass
class Char(Node):
    value: str  # Single character

@dataclass
class Var(Node):
    name: str

@dataclass
class Lambda(Node):
    param: str
    body: Node

@dataclass
class App(Node):
    func: Node
    arg: Node

@dataclass
class BinOp(Node):
    left: Node
    op: str
    right: Node

@dataclass
class Let(Node):
    name: str
    value: Node
    body: Node

@dataclass
class FuncDef(Node):
    name: str
    patterns: list[Pattern]
    body: Node

@dataclass
class TypeSig(Node):
    name: str
    type_expr: Node

@dataclass
class TypeArrow(Node):
    left: Node
    right: Node
    
    def __str__(self):
        return f"{self.left} -> {self.right}"

@dataclass
class TypeVar(Node):
    name: str
    
    def __str__(self):
        return self.name

@dataclass
class If(Node):
    condition: Node
    then_branch: Node
    else_branch: Node

@dataclass
class List(Node):
    elements: list[Node]
    
    def __str__(self):
        # Check if this is a string (list of single-character strings)
        if (self.elements and 
            all(isinstance(elem, str) and len(elem) == 1 for elem in self.elements)):
            return '"' + ''.join(self.elements) + '"'
        
        # Format as [elem1, elem2, elem3]
        element_strs = []
        for elem in self.elements:
            if hasattr(elem, 'value'):
                element_strs.append(str(elem.value))
            else:
                element_strs.append(str(elem))
        return f"[{', '.join(element_strs)}]"
    
    def __repr__(self):
        return self.__str__()

@dataclass
class Tuple(Node):
    elements: list[Node]

@dataclass
class StringLiteral(Node):
    value: str

@dataclass
class Match(Node):
    expr: Node
    cases: list[Case]

@dataclass
class Case(Node):
    pattern: Pattern
    body: Node

# Patterns
@dataclass
class Pattern(Node):
    pass

@dataclass
class PatternVar(Pattern):
    name: str

@dataclass
class PatternWildcard(Pattern):
    pass

@dataclass
class PatternList(Pattern):
    elements: list[Pattern]

@dataclass
class PatternCons(Pattern):
    head: Pattern
    tail: Pattern

@dataclass
class PatternLiteral(Pattern):
    value: Any

@dataclass
class PatternTuple(Pattern):
    elements: list[Pattern]

# Arithmetic operations
@dataclass
class Add(Node):
    left: Node
    right: Node

@dataclass
class Sub(Node):
    left: Node
    right: Node

@dataclass
class Mul(Node):
    left: Node
    right: Node

@dataclass
class Div(Node):
    left: Node
    right: Node

# Comparison operations
@dataclass
class Eq(Node):
    left: Node
    right: Node

@dataclass
class Lt(Node):
    left: Node
    right: Node

@dataclass
class Gt(Node):
    left: Node
    right: Node

# List constructor
@dataclass
class Cons(Node):
    head: Node
    tail: Node

# Error node
@dataclass
class Error(Node):
    message: str

# Module system nodes
@dataclass
class ModuleDecl(Node):
    name: str
    exports: list[str]

@dataclass
class ImportStmt(Node):
    module_name: str

@dataclass
class Program(Node):
    module_decl: ModuleDecl | None
    imports: list[ImportStmt]
    items: list[Node]

# Algebraic Data Types (ADTs)
@dataclass
class DataDecl(Node):
    name: str
    type_params: list[str]  # Type variables like 'a', 'b'
    constructors: list['Constructor']

@dataclass
class Constructor(Node):
    name: str
    fields: list[Node]  # Type expressions for each field

# Type Classes (Traits)
@dataclass
class TraitDecl(Node):
    name: str
    type_var: str
    constraints: list[str]  # Supertraits
    methods: list[TypeSig]

@dataclass
class TraitImpl(Node):
    trait_name: str
    type_name: str
    constraints: list[str]  # Where clauses
    methods: list[FuncDef]

# Guards for pattern matching
@dataclass
class GuardedCase(Node):
    pattern: Pattern
    guard: Node  # Boolean expression
    body: Node
