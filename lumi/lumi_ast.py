# lumi_ast.py - AST nodes for the lumi language
class Node:
    pass

class Int(Node):
    def __init__(self, value):
        self.value = value

class Bool(Node):
    def __init__(self, value):
        self.value = value

class Var(Node):
    def __init__(self, name):
        self.name = name

class Lambda(Node):
    def __init__(self, args, body):
        self.args = args    # list of str
        self.body = body

class App(Node):
    def __init__(self, func, args):  # args = list of Nodes
        self.func = func
        self.args = args

class Let(Node):
    def __init__(self, name, value, body, rec=False):
        self.name = name
        self.value = value
        self.body = body
        self.rec = rec

class If(Node):
    def __init__(self, cond, then, else_):
        self.cond = cond
        self.then = then
        self.else_ = else_

class List(Node):
    def __init__(self, elements):
        self.elements = elements

class StringLiteral(Node):
    def __init__(self, value):  # z.B. "Hello"
        self.value = value

class Match(Node):
    def __init__(self, expr, patterns):
        self.expr = expr
        self.patterns = patterns  # list of (pattern, body) tuples

class Pattern(Node):
    pass

class PatternVar(Pattern):
    def __init__(self, name):
        self.name = name

class PatternWildcard(Pattern):
    pass

class PatternList(Pattern):
    def __init__(self, elements):
        self.elements = elements

class PatternCons(Pattern):
    def __init__(self, head, tail):
        self.head = head
        self.tail = tail

class PatternLiteral(Pattern):
    def __init__(self, value):
        self.value = value

class Cons(Node):
    def __init__(self, head, tail):
        self.head = head
        self.tail = tail

class Error(Node):
    def __init__(self, message):
        self.message = message

# Primitives that need to be built into the interpreter
class Print(Node):
    def __init__(self, value):
        self.value = value

class PrintChar(Node):
    def __init__(self, char):
        self.char = char

class Add(Node):
    def __init__(self, left, right):
        self.left = left
        self.right = right

class Sub(Node):
    def __init__(self, left, right):
        self.left = left
        self.right = right

class Eq(Node):
    def __init__(self, left, right):
        self.left = left
        self.right = right

class Lt(Node):
    def __init__(self, left, right):
        self.left = left
        self.right = right

class Gt(Node):
    def __init__(self, left, right):
        self.left = left
        self.right = right
