"""Lark-based parser for the lumi language

Uses Lark to parse lumi syntax into AST nodes.
"""
from lark import Lark, Transformer
from ast_nodes import *

# Lark grammar for lumi language
LUMI_GRAMMAR = r"""
start: program

program: item*

item: statement _NEWLINE*

statement: type_signature
         | function_definition  
         | expression

expression: application
         | primary

application: primary primary+   -> app_multi

primary: NUMBER           -> number
       | STRING           -> string
       | BOOLEAN          -> boolean
       | IDENTIFIER       -> identifier
       | "(" expression ")"
       | list_expr
       | if_expr
       | let_expr
       | lambda_expr
       | match_expr

list_expr: "[" [expression ("," expression)*] "]"  -> list_literal

if_expr: "if" expression "then" expression "else" expression  -> if_then_else

let_expr: "let" IDENTIFIER "=" expression "in" expression  -> let_in

lambda_expr: "\\" pattern+ "->" expression  -> lambda

match_expr: "match" expression "with" "|"? match_case ("|" match_case)*  -> match_with

match_case: pattern "->" expression  -> match_case

pattern: NUMBER                -> pattern_number
       | STRING                -> pattern_string  
       | BOOLEAN               -> pattern_boolean
       | IDENTIFIER            -> pattern_var
       | "_"                   -> pattern_wildcard
       | "(" pattern ")"
       | "[" [pattern ("," pattern)*] "]"  -> pattern_list

type_signature: IDENTIFIER "::" type  -> type_sig

function_definition: IDENTIFIER pattern+ "=" expression  -> func_def

type: type_atom ("->" type)*  -> type_arrow_right

type_atom: IDENTIFIER         -> type_var
         | "(" type ")"

NUMBER: /\d+/
STRING: /"([^"\\]|\\.)*"/
BOOLEAN: "True" | "False"
IDENTIFIER: /[a-zA-Z_][a-zA-Z0-9_']*/

_NEWLINE: /\r?\n/

%import common.WS_INLINE
%ignore WS_INLINE
"""

class LumiTransformer(Transformer):
    """Transform parse tree to AST nodes"""
    
    def start(self, items):
        return items[0]
    
    def program(self, items):
        # Filter out None values (from newlines)
        definitions = [item for item in items if item is not None]
        return Program(definitions=definitions)
    
    def item(self, items):
        return items[0]  # Return the statement, ignore newlines
    
    def statement(self, items):
        return items[0]
    
    def type_sig(self, items):
        name, type_expr = items
        return TypeSig(name=name.value, type_expr=type_expr)
    
    def func_def(self, items):
        name = str(items[0])
        patterns = []
        body = items[-1]
        
        # Convert parameter items to pattern objects
        for item in items[1:-1]:  # Skip name and body
            if hasattr(item, 'type') and item.type == 'IDENTIFIER':
                patterns.append(PatternVar(name=str(item)))
            elif hasattr(item, 'data') and item.data == 'pattern':
                # Extract pattern from Tree
                patterns.append(item.children[0])
            else:
                patterns.append(item)  # Already a pattern object
                
        return FuncDef(name=name, patterns=patterns, body=body)
    
    def type_arrow_right(self, items):
        if len(items) == 1:
            return items[0]
        else:
            # Build right-associative arrow types
            result = items[-1]
            for i in range(len(items) - 2, -1, -1):
                result = TypeArrow(left=items[i], right=result)
            return result
    
    def type_var(self, items):
        return TypeVar(name=items[0].value)
    
    def expression(self, items):
        return items[0]
    
    def app_multi(self, items):
        # Function application: f a b c -> App(App(App(f, a), b), c)
        result = items[0]
        for arg in items[1:]:
            result = App(func=result, arg=arg)
        return result
    
    def number(self, items):
        return Number(value=int(items[0]))
    
    def string(self, items):
        # Remove quotes
        return String(value=items[0][1:-1])
    
    def boolean(self, items):
        return Boolean(value=items[0] == "True")
    
    def identifier(self, items):
        return Variable(name=str(items[0]))
    
    def list_literal(self, items):
        return List(elements=items)
    
    def if_then_else(self, items):
        _, condition, _, then_branch, _, else_branch = items
        return If(condition=condition, then_branch=then_branch, else_branch=else_branch)
    
    def let_in(self, items):
        _, name, _, value, _, body = items
        return Let(name=str(name), value=value, body=body)
    
    def lambda_expr(self, items):
        patterns = items[:-1]  # All but last
        body = items[-1]      # Last item
        # Convert to nested lambdas for multiple parameters
        result = body
        for pattern in reversed(patterns):
            if hasattr(pattern, 'type') and pattern.type == 'IDENTIFIER':
                result = Lambda(param=str(pattern), body=result)
            else:
                result = Lambda(param=str(pattern), body=result)
        return result
    
    def match_with(self, items):
        _, expr, _, *cases = items
        return Match(expr=expr, cases=cases)
    
    def match_case(self, items):
        pattern, _, body = items
        return Case(pattern=pattern, body=body)
    
    def pattern_number(self, items):
        return PatternLiteral(value=int(items[0]))
    
    def pattern_string(self, items):
        return PatternLiteral(value=items[0][1:-1])  # Remove quotes
    
    def pattern_boolean(self, items):
        return PatternLiteral(value=items[0] == "True")
    
    def pattern_var(self, items):
        return PatternVar(name=str(items[0]))
    
    def pattern_wildcard(self, items):
        return PatternWildcard()
    
    def pattern_list(self, items):
        return PatternList(patterns=items)

# Create the parser
lumi_parser = Lark(LUMI_GRAMMAR, parser='lalr')
transformer = LumiTransformer()

def parse_lumi_string(code):
    """Parse lumi code string and return AST"""
    try:
        tree = lumi_parser.parse(code)
        return transformer.transform(tree)
    except Exception as e:
        raise SyntaxError(f"Parse error: {e}") from e

def parse_lumi_file(filename):
    """Parse lumi file and return AST"""
    with open(filename) as f:
        content = f.read()
    return parse_lumi_string(content)
