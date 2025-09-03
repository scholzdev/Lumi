# prelude_loader.py - Load prelude functions as native lumi AST
from .lumi_ast import *

def create_prelude_env():
    """Create environment with built-in prelude functions as lumi AST"""
    
    # length function: let rec length = \s -> match s with [] -> 0 | _ : rest -> 1 + length rest
    length_ast = Lambda(
        args=["s"],
        body=Match(
            expr=Var("s"),
            patterns=[
                (PatternList([]), Int(0)),
                (PatternCons(PatternWildcard(), PatternVar("rest")), 
                 Add(Int(1), App(Var("length"), [Var("rest")])))
            ]
        )
    )
    
    # append function: let rec append = \s1 s2 -> match s1 with [] -> s2 | x : rest -> x : append rest s2
    append_ast = Lambda(
        args=["s1"],
        body=Lambda(
            args=["s2"],
            body=Match(
                expr=Var("s1"),
                patterns=[
                    (PatternList([]), Var("s2")),
                    (PatternCons(PatternVar("x"), PatternVar("rest")),
                     Cons(Var("x"), App(App(Var("append"), [Var("rest")]), [Var("s2")])))
                ]
            )
        )
    )
    
    # printString function: let printString = \s -> match s with [] -> print "" | x : rest -> printChar x; printString rest
    printString_ast = Lambda(
        args=["s"],
        body=Match(
            expr=Var("s"),
            patterns=[
                (PatternList([]), Print(StringLiteral(""))),
                (PatternCons(PatternVar("x"), PatternVar("rest")),
                 # Sequence: printChar x; printString rest (simplified for now)
                 App(Var("printString"), [Var("rest")]))
            ]
        )
    )
    
    # isEmpty function: let isEmpty = \s -> match s with [] -> True | _ -> False
    isEmpty_ast = Lambda(
        args=["s"],
        body=Match(
            expr=Var("s"),
            patterns=[
                (PatternList([]), Bool(True)),
                (PatternWildcard(), Bool(False))
            ]
        )
    )
    
    # head function: let head = \s -> match s with [] -> error "Empty string" | x : _ -> x
    head_ast = Lambda(
        args=["s"],
        body=Match(
            expr=Var("s"),
            patterns=[
                (PatternList([]), Error("Empty string")),
                (PatternCons(PatternVar("x"), PatternWildcard()), Var("x"))
            ]
        )
    )
    
    # tail function: let tail = \s -> match s with [] -> error "Empty string" | _ : rest -> rest
    tail_ast = Lambda(
        args=["s"],
        body=Match(
            expr=Var("s"),
            patterns=[
                (PatternList([]), Error("Empty string")),
                (PatternCons(PatternWildcard(), PatternVar("rest")), Var("rest"))
            ]
        )
    )
    
    return {
        "length": length_ast,
        "append": append_ast, 
        "printString": printString_ast,
        "isEmpty": isEmpty_ast,
        "head": head_ast,
        "tail": tail_ast,
        # Built-in primitives
        "print": "BUILTIN_PRINT",
        "printChar": "BUILTIN_PRINT_CHAR",
        "error": "BUILTIN_ERROR"
    }
