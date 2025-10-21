"""Lark-based parser for the lumi language

Uses Lark to parse lumi syntax into AST nodes.
"""
from lark import Lark, Transformer
from .ast_nodes import *

# Lark grammar for lumi language
LUMI_GRAMMAR = r"""
start: program

program: module_header import_decl* item*

module_header: "module" (IDENTIFIER | CONSTRUCTOR) "(" [export_list] ")" "where" _NEWLINE*  -> module_decl
             | "module" (IDENTIFIER | CONSTRUCTOR) "where" _NEWLINE*  -> module_decl_no_exports
             | -> empty_module

export_list: (IDENTIFIER | CONSTRUCTOR) ("," (IDENTIFIER | CONSTRUCTOR))*  -> exports

import_decl: "import" (IDENTIFIER | CONSTRUCTOR) ("(" export_list ")")? _NEWLINE*  -> import_stmt

item: statement _NEWLINE*

statement: data_decl
         | trait_decl
         | trait_impl
         | type_signature
         | function_def
         | expression

function_def: IDENTIFIER pattern* "=" expression  -> func_def

type_signature: IDENTIFIER "::" type  -> type_sig

data_decl: "data" CONSTRUCTOR type_var* "=" constructor ("|" constructor)*  -> data_declaration

constructor: CONSTRUCTOR type_atom*  -> data_constructor

trait_decl: "trait" IDENTIFIER IDENTIFIER "where" _NEWLINE+ trait_method+  -> trait_declaration

trait_impl: "implement" IDENTIFIER IDENTIFIER "where" _NEWLINE+ function_def+  -> trait_implementation
          | "impl" IDENTIFIER IDENTIFIER "where" _NEWLINE+ function_def+  -> trait_implementation

trait_method: IDENTIFIER "::" type _NEWLINE*  -> trait_method_sig

expression: fexp  -> expression_value

fexp: infixexp  -> fexp_expr

infixexp: lapp (infixop lapp)*  -> infix_expr

lapp: aexp+  -> app_or_single

aexp: qvar
    | literal
    | "(" expression ")"
    | list_expr
    | tuple_expr
    | "(" op_section ")"  -> op_section_expr
    | let_expr
    | lambda_expr
    | match_expr

op_section: infixop expression  -> left_section
          | expression infixop  -> right_section

infixop: "+"  -> plus_op
       | "-"  -> minus_op
       | "*"  -> mult_op
       | "/"  -> div_op
       | "++" -> concat_op
       | "==" -> eq_op
       | "/=" -> neq_op
       | "<"  -> lt_op
       | ">"  -> gt_op
       | "<=" -> le_op
       | ">=" -> ge_op
       | "&&" -> and_op
       | "||" -> or_op
       | ":"  -> cons_op

qvar: IDENTIFIER  -> identifier
    | CONSTRUCTOR -> constructor_var

literal: NUMBER   -> number
       | STRING   -> string
       | CHAR     -> char
       | BOOLEAN  -> boolean

list_expr: "[" [expression ("," expression)*] "]"  -> list_literal

tuple_expr: "(" expression "," expression ("," expression)* ")"  -> tuple_literal

if_expr: "if" expression "then" expression "else" expression  -> if_then_else

let_expr: "let" IDENTIFIER "=" expression "in" expression  -> let_in

lambda_expr: "\\" pattern+ "->" expression  -> lambda_expr

match_expr: "match" expression "with" _NEWLINE? "|"? match_case ("|" match_case)*  -> match_with

match_case: pattern ("if" expression)? "->" expression _NEWLINE?  -> match_case

pattern: NUMBER                -> pattern_number
       | STRING                -> pattern_string  
       | BOOLEAN               -> pattern_boolean
       | CHAR                  -> pattern_char
       | IDENTIFIER            -> pattern_var
       | "_"                   -> pattern_wildcard
       | "(" pattern ")"
       | "[" [pattern ("," pattern)*] "]"  -> pattern_list
       | "(" pattern ":" pattern ")"       -> pattern_cons
       | "(" pattern "," pattern ("," pattern)* ")"  -> pattern_tuple

type: type_atom ("->" type)?  -> type_arrow_right

type_var: IDENTIFIER
type_atom: IDENTIFIER
         | "(" type ")"
         | "[" type "]"

IDENTIFIER: /[a-z][a-zA-Z0-9_']*/
CONSTRUCTOR: /[A-Z][a-zA-Z0-9_']*/
NUMBER: /\d+/
STRING: /"([^"\\]|\\.)*"/
CHAR: /'([^'\\]|\\.)'/
BOOLEAN: "True" | "False"

// Comments
COMMENT: /--[^\r\n]*/

_NEWLINE: /\r?\n/

%import common.WS_INLINE
%ignore WS_INLINE
%ignore COMMENT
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
        # items = [IDENTIFIER, pattern1, pattern2, ..., expression]
        name = items[0]
        patterns = items[1:-1]  # All items except first (name) and last (expression)
        body = items[-1]
        return FuncDef(name=name.value, patterns=patterns, body=body)
    
    def expression_value(self, items):
        return items[0]
    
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
    
    def func_def(self, items):
        name = items[0].value
        patterns = items[1:-1]  # All items except first (name) and last (body)
        body = items[-1]
        return FuncDef(name=name, patterns=patterns, body=body)
    
    def var_def(self, items):
        name = items[0].value
        value = items[1]  # Skip the "=" token
        return Let(name=name, value=value, body=Var(name=name))  # Simple variable binding

    def app_or_single(self, items):
        # If only one item, return it directly
        if len(items) == 1:
            return items[0]
        # If multiple items, create left-associative application
        result = items[0]
        for arg in items[1:]:
            result = App(func=result, arg=arg)
        return result
    
    def fexp_expr(self, items):
        """Transform fexp - function expression"""
        return items[0]
    
    def infix_expr(self, items):
        """Transform infix expressions with binary operators"""
        if len(items) == 1:
            return items[0]
        # Build left-associative binary operation chain
        result = items[0]
        for i in range(1, len(items), 2):
            op = items[i]
            right = items[i + 1]
            result = BinOp(left=result, op=op, right=right)
        return result

    def lapp(self, items):
        """Transform left-associative application"""
        return self.app_or_single(items)

    # Operator transformers
    def plus_op(self, items):
        return "+"
    
    def minus_op(self, items):
        return "-"
    
    def mult_op(self, items):
        return "*"
    
    def div_op(self, items):
        return "/"
    
    def eq_op(self, items):
        return "=="
    
    def neq_op(self, items):
        return "/="
    
    def lt_op(self, items):
        return "<"
    
    def gt_op(self, items):
        return ">"
    
    def le_op(self, items):
        return "<="
    
    def ge_op(self, items):
        return ">="
    
    def and_op(self, items):
        return "&&"
    
    def or_op(self, items):
        return "||"
    
    def cons_op(self, items):
        return ":"
    
    def concat_op(self, items):
        return "++"
    
    def number(self, items):
        return Int(value=int(items[0]))

    def string(self, items):
        # Remove quotes and convert to list of chars
        string_value = items[0][1:-1]  # Remove quotes
        # Process escape sequences
        string_value = string_value.replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\')
        # Check if it's a single character (for Char type)
        if len(string_value) == 1:
            # Single character becomes a Char wrapped in a List
            return List(elements=[Char(value=string_value)])
        return List(elements=[Char(value=c) for c in string_value])

    def char(self, items):
        # Remove quotes and handle escape sequences for single character
        char_content = items[0][1:-1]  # Remove surrounding quotes
        if char_content.startswith('\\'):
            # Handle escape sequences
            if char_content == '\\n':
                return Char(value='\n')
            elif char_content == '\\t':
                return Char(value='\t')
            elif char_content == '\\r':
                return Char(value='\r')
            elif char_content == '\\\\':
                return Char(value='\\')
            elif char_content == "\\'":
                return Char(value="'")
            else:
                return Char(value=char_content[1:])  # For other escapes
        else:
            return Char(value=char_content)

    def boolean(self, items):
        return Bool(value=items[0] == "True")

    def identifier(self, items):
        return Var(items[0].value)
    
    def constructor_var(self, items):
        # Constructor used as a value (e.g., Nothing, Just)
        return Var(items[0].value)
    
    def aexp(self, items):
        """Transform aexp - atomic expression"""
        return items[0]  # Just pass through the single item
        
    def qvar(self, items):
        """Transform qvar - qualified variable"""
        return items[0]  # Just pass through the identifier
    
    def op_section_expr(self, items):
        """Transform operator section"""
        return items[0]
    
    def left_section(self, items):
        """Transform left section like (+1) into lambda x -> x + 1"""
        op_str = items[0]  # This is already the operator string from the transformer
        expr = items[1]
        # Create lambda: lambda x -> x op expr
        # BinOp(left, op, right)
        body = BinOp(left=Var("_x"), op=op_str, right=expr)
        return Lambda(param="_x", body=body)
    
    def right_section(self, items):
        """Transform right section like (1+) into lambda x -> 1 + x"""
        expr = items[0]
        op_str = items[1]  # This is already the operator string from the transformer
        # Create lambda: lambda x -> expr op x
        # BinOp(left, op, right)
        body = BinOp(left=expr, op=op_str, right=Var("_x"))
        return Lambda(param="_x", body=body)
    
    def list_literal(self, items):
        # Filter out None values (from empty lists)
        filtered_items = [item for item in items if item is not None]
        return List(elements=filtered_items)
    
    def tuple_literal(self, items):
        return Tuple(elements=items)
    
    def if_then_else(self, items):
        # Handle both cases: 6 items (if expr then expr else expr) or 3 items (expr expr expr)
        if len(items) == 6:
            _, condition, _, then_branch, _, else_branch = items
        elif len(items) == 3:
            condition, then_branch, else_branch = items
        else:
            raise ValueError(f"if_then_else expects 3 or 6 items, got {len(items)}: {items}")
        return If(condition=condition, then_branch=then_branch, else_branch=else_branch)
    
    def let_in(self, items):
        # Handle both cases: 6 items (let name = value in body) or 3 items (name value body)
        if len(items) == 6:
            _, name, _, value, _, body = items
        elif len(items) == 3:
            name, value, body = items
        else:
            msg = f"let_in expects 3 or 6 items, got {len(items)}: {items}"
            raise ValueError(msg)
        return Let(name=str(name), value=value, body=body)
    
    def lambda_expr(self, items):
        patterns = items[:-1]  # All but last
        body = items[-1]      # Last item
        # Convert to nested lambdas for multiple parameters
        result = body
        for pattern in reversed(patterns):
            # Extract parameter name from pattern
            if hasattr(pattern, 'name'):
                param_name = pattern.name
            elif hasattr(pattern, 'type') and pattern.type == 'IDENTIFIER':
                param_name = str(pattern)
            else:
                param_name = str(pattern)
            result = Lambda(param=param_name, body=result)
        return result
    
    
    def match_with(self, items):
        # Filter out None values (from newlines) and extract expression and cases
        filtered_items = [item for item in items if item is not None]
        expr = filtered_items[0]  # The expression to match
        cases = filtered_items[1:]  # All the cases
        return Match(expr=expr, cases=cases)
    
    def match_case(self, items):
        # Filter out None values (from newlines)
        filtered_items = [item for item in items if item is not None]
        if len(filtered_items) == 3:
            # Pattern with guard: pattern, guard_expr, body
            pattern, guard, body = filtered_items
            return GuardedCase(pattern=pattern, guard=guard, body=body)
        else:
            # Pattern without guard: pattern, body
            pattern, body = filtered_items
            return Case(pattern=pattern, body=body)
    
    def pattern_number(self, items):
        return PatternLiteral(value=int(items[0]))
    
    def pattern_string(self, items):
        return PatternLiteral(value=items[0][1:-1])  # Remove quotes
    
    def pattern_char(self, items):
        char_str = items[0][1:-1]  # Remove quotes 'a' -> a
        return PatternLiteral(value=char_str)
    
    def pattern_boolean(self, items):
        return PatternLiteral(value=items[0] == "True")
    
    def pattern_var(self, items):
        return PatternVar(name=str(items[0]))
    
    def pattern_wildcard(self, items):
        return PatternWildcard()
    
    def pattern_list(self, items):
        # Handle empty list pattern []
        if not items or (len(items) == 1 and items[0] is None):
            return PatternList(elements=[])
        return PatternList(elements=items)
    
    def pattern_cons(self, items):
        if len(items) >= 2:
            head_pattern = items[0]
            tail_pattern = items[-1]  # Take the last item
            return PatternCons(head=head_pattern, tail=tail_pattern)
        raise ValueError(f"pattern_cons expects at least 2 items, got {len(items)}")
    
    def pattern_tuple(self, items):
        return PatternTuple(elements=items)
    
    # Module system transformers
    def module_decl(self, items):
        # items: [IDENTIFIER, export_list]
        name = items[0].value
        exports = items[1] if len(items) > 1 else []
        return ModuleDecl(name=name, exports=exports)
    
    def module_decl_no_exports(self, items):
        # items: [IDENTIFIER]
        name = items[0].value
        return ModuleDecl(name=name, exports=[])
    
    def empty_module(self, items):
        return None  # No module declaration
    
    def exports(self, items):
        return [item.value for item in items]
    
    def import_stmt(self, items):
        module_name = items[0].value
        return ImportStmt(module_name=module_name)
    
    def data_declaration(self, items):
        # data Maybe a = Nothing | Just a
        type_name = items[0]
        # Collect type parameters (all items before '=' that are identifiers)
        type_params = []
        constructors_start = 0
        for i, item in enumerate(items[1:], 1):
            if isinstance(item, Constructor):
                constructors_start = i
                break
            else:
                # It's a type parameter
                type_params.append(item)
        
        constructors = items[constructors_start:]
        return DataDecl(name=type_name, type_params=type_params, constructors=constructors)
    
    def data_constructor(self, items):
        # Just a  or  Nothing  or  Cons a (List a)
        constructor_name = items[0]
        fields = items[1:]  # Type expressions for fields
        return Constructor(name=constructor_name, fields=fields)
    
    def trait_declaration(self, items):
        # trait Showable a where
        #     show :: a -> String
        trait_name = items[0]
        type_var = items[1]
        methods = [TypeSig(name=method.name, type_expr=method.type_expr) for method in items[2:]]
        return TraitDecl(name=trait_name, type_var=type_var, constraints=[], methods=methods)
    
    def trait_implementation(self, items):
        # implement TraitName TypeName where methods
        trait_name = items[0].value
        type_name = items[1].value
        # All remaining items should be FuncDef
        methods = [item for item in items[2:] if isinstance(item, FuncDef)]
        return TraitImpl(trait_name=trait_name, type_name=type_name, constraints=[], methods=methods)
    
    def trait_method_sig(self, items):
        name = items[0].value
        type_expr = items[1]
        return TypeSig(name=name, type_expr=type_expr)
    
    def program(self, items):
        # items: [module_header, import_decl*, item*]
        module_decl = None
        imports = []
        program_items = []
        
        for item in items:
            if isinstance(item, ModuleDecl):
                module_decl = item
            elif isinstance(item, ImportStmt):
                imports.append(item)
            elif item is not None:  # Skip None values from newlines
                program_items.append(item)
        
        return Program(module_decl=module_decl, imports=imports, items=program_items)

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
