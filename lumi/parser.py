# parser.py - Parser for lumi language syntax
import re
from .ast import *

class Token:
    def __init__(self, type_, value, line=0, col=0):
        self.type = type_
        self.value = value
        self.line = line
        self.col = col
    
    def __repr__(self):
        return f"Token({self.type}, {self.value!r})"

class Lexer:
    TOKEN_PATTERNS = [
        ('COMMENT', r'--.*'),
        ('NUMBER', r'\d+'),
        ('STRING', r'"([^"\\]|\\.)*"'),
        ('CHAR', r"'([^'\\]|\\.)'"),
        ('LET', r'\blet\b'),
        ('REC', r'\brec\b'),
        ('IN', r'\bin\b'),
        ('IF', r'\bif\b'),
        ('THEN', r'\bthen\b'),
        ('ELSE', r'\belse\b'),
        ('MATCH', r'\bmatch\b'),
        ('WITH', r'\bwith\b'),
        ('TYPE', r'\btype\b'),
        ('USE', r'\buse\b'),
        ('TRUE', r'\bTrue\b'),
        ('FALSE', r'\bFalse\b'),
        ('LAMBDA', r'\\'),
        ('ARROW', r'->'),
        ('CONS', r':'),
        ('PIPE', r'\|'),
        ('EQUALS', r'=='),
        ('ASSIGN', r'='),
        ('PLUS', r'\+'),
        ('MINUS', r'-'),
        ('MULTIPLY', r'\*'),
        ('DIVIDE', r'/'),
        ('LT', r'<'),
        ('GT', r'>'),
        ('LPAREN', r'\('),
        ('RPAREN', r'\)'),
        ('LBRACKET', r'\['),
        ('RBRACKET', r'\]'),
        ('COMMA', r','),
        ('SEMICOLON', r';'),
        ('IDENTIFIER', r'[a-zA-Z_][a-zA-Z0-9_]*'),
        ('WILDCARD', r'_'),
        ('WHITESPACE', r'\s+'),
    ]
    
    def __init__(self, text):
        self.text = text
        self.tokens = []
        self.pos = 0
        
    def tokenize(self):
        lines = self.text.split('\n')
        for line_num, line in enumerate(lines):
            self._tokenize_line(line, line_num)
        return [t for t in self.tokens if t.type != 'WHITESPACE' and t.type != 'COMMENT']
    
    def _tokenize_line(self, line, line_num):
        pos = 0
        while pos < len(line):
            matched = False
            for token_type, pattern in self.TOKEN_PATTERNS:
                regex = re.compile(pattern)
                match = regex.match(line, pos)
                if match:
                    value = match.group(0)
                    self.tokens.append(Token(token_type, value, line_num, pos))
                    pos = match.end()
                    matched = True
                    break
            
            if not matched:
                raise SyntaxError(f"Unexpected character '{line[pos]}' at line {line_num}, column {pos}")

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        
    def current_token(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None
    
    def consume(self, expected_type=None):
        token = self.current_token()
        if token is None:
            raise SyntaxError("Unexpected end of input")
        if expected_type and token.type != expected_type:
            raise SyntaxError(f"Expected {expected_type}, got {token.type}")
        self.pos += 1
        return token
    
    def peek(self, offset=0):
        pos = self.pos + offset
        if pos < len(self.tokens):
            return self.tokens[pos]
        return None
    
    def parse(self):
        """Parse a lumi program (sequence of declarations and expressions)"""
        statements = []
        while self.current_token() is not None:
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
        
        if len(statements) == 1:
            return statements[0]
        elif len(statements) > 1:
            # Chain multiple statements with nested lets
            result = statements[-1]
            for stmt in reversed(statements[:-1]):
                if isinstance(stmt, tuple) and stmt[0] == 'let':
                    _, name, value, rec = stmt
                    result = Let(name=name, value=value, body=result)
                elif isinstance(stmt, tuple) and stmt[0] == 'use':
                    _, module_name = stmt
                    # For now, just continue - we'll handle imports later
                    pass
        return result
    
    def parse_statement(self):
        """Parse a top-level statement"""
        token = self.current_token()
        if not token:
            return None
            
        if token.type == 'USE':
            return self.parse_use()
        elif token.type == 'LET':
            return self.parse_let_statement()
        else:
            return self.parse_expression()
    
    def parse_use(self):
        """Parse: use module_name"""
        self.consume('USE')
        module_name = self.consume('IDENTIFIER').value
        return ('use', module_name)
    
    def parse_let_statement(self):
        """Parse: let [rec] name = value"""
        self.consume('LET')
        
        rec = False
        if self.current_token() and self.current_token().type == 'REC':
            rec = True
            self.consume('REC')
        
        name = self.consume('IDENTIFIER').value
        self.consume('ASSIGN')
        value = self.parse_expression()
        
        return ('let', name, value, rec)
    
    def parse_expression(self):
        """Parse expressions with operator precedence"""
        return self.parse_let_expr()
    
    def parse_let_expr(self):
        """Parse: let [rec] name = value in body"""
        if self.current_token() and self.current_token().type == 'LET':
            self.consume('LET')
            
            rec = False
            if self.current_token() and self.current_token().type == 'REC':
                rec = True
                self.consume('REC')
            
            name = self.consume('IDENTIFIER').value
            self.consume('ASSIGN')
            value = self.parse_expression()
            self.consume('IN')
            body = self.parse_expression()
            
            return Let(name=name, value=value, body=body)
        
        return self.parse_if_expr()
    
    def parse_if_expr(self):
        """Parse: if cond then expr else expr"""
        if self.current_token() and self.current_token().type == 'IF':
            self.consume('IF')
            cond = self.parse_expression()
            self.consume('THEN')
            then_expr = self.parse_expression()
            self.consume('ELSE')
            else_expr = self.parse_expression()
            
            return If(condition=cond, then_branch=then_expr, else_branch=else_expr)
        
        return self.parse_match_expr()
    
    def parse_match_expr(self):
        """Parse: match expr with pattern -> body | ..."""
        if self.current_token() and self.current_token().type == 'MATCH':
            self.consume('MATCH')
            expr = self.parse_expression()
            self.consume('WITH')
            
            patterns = []
            while True:
                if self.current_token() and self.current_token().type == 'PIPE':
                    self.consume('PIPE')
                
                pattern = self.parse_pattern()
                self.consume('ARROW')
                body = self.parse_expression()
                patterns.append((pattern, body))
                
                if not (self.current_token() and self.current_token().type == 'PIPE'):
                    break
            
            return Match(expr=expr, cases=patterns)
        
        return self.parse_lambda_expr()
    
    def parse_lambda_expr(self):
        """Parse: \\arg1 arg2 -> body"""
        if self.current_token() and self.current_token().type == 'LAMBDA':
            self.consume('LAMBDA')
            
            # Only parse one parameter for now
            param = self.consume('IDENTIFIER').value
            
            self.consume('ARROW')
            body = self.parse_expression()
            
            return Lambda(param=param, body=body)
        
        return self.parse_binary_expr()
    
    def parse_binary_expr(self):
        """Parse binary expressions with precedence"""
        return self.parse_comparison()
    
    def parse_comparison(self):
        """Parse comparison operators: ==, <, >"""
        left = self.parse_addition()
        
        while self.current_token() and self.current_token().type in ['EQUALS', 'LT', 'GT']:
            op = self.consume().type
            right = self.parse_addition()
            
            if op == 'EQUALS':
                left = Eq(left=left, right=right)
            elif op == 'LT':
                left = Lt(left=left, right=right)
            elif op == 'GT':
                left = Gt(left=left, right=right)
        
        return left
    
    def parse_addition(self):
        """Parse + and - operators"""
        left = self.parse_multiplication()
        
        while self.current_token() and self.current_token().type in ['PLUS', 'MINUS']:
            op = self.consume().type
            right = self.parse_multiplication()
            
            if op == 'PLUS':
                left = Add(left=left, right=right)
            elif op == 'MINUS':
                left = Sub(left=left, right=right)
        
        return left
    
    def parse_multiplication(self):
        """Parse * and / operators"""
        left = self.parse_cons()
        
        while self.current_token() and self.current_token().type in ['MULTIPLY', 'DIVIDE']:
            op = self.consume().type
            right = self.parse_cons()
            
            if op == 'MULTIPLY':
                left = Mul(left=left, right=right)
            elif op == 'DIVIDE':
                left = Div(left=left, right=right)
        
        return left
    
    def parse_cons(self):
        """Parse cons operator :"""
        left = self.parse_application()
        
        if self.current_token() and self.current_token().type == 'CONS':
            self.consume('CONS')
            right = self.parse_cons()  # Right associative
            return Cons(head=left, tail=right)
        
        return left
    
    def parse_application(self):
        """Parse function application: f x y z"""
        expr = self.parse_primary()
        
        while (self.current_token() and 
               self.current_token().type in ['IDENTIFIER', 'NUMBER', 'STRING', 'LPAREN', 'LBRACKET', 'TRUE', 'FALSE']):
            arg = self.parse_primary()
            expr = App(func=expr, arg=arg)
        
        return expr
    
    def parse_primary(self):
        """Parse primary expressions: literals, variables, parenthesized expressions"""
        token = self.current_token()
        
        if not token:
            raise SyntaxError("Unexpected end of input")
        
        if token.type == 'NUMBER':
            self.consume()
            return Int(int(token.value))
        
        elif token.type == 'STRING':
            self.consume()
            # Remove quotes and handle escape sequences
            value = token.value[1:-1].replace('\\"', '"').replace('\\\\', '\\')
            return StringLiteral(value)
        
        elif token.type == 'TRUE':
            self.consume()
            return Bool(True)
        
        elif token.type == 'FALSE':
            self.consume()
            return Bool(False)
        
        elif token.type == 'IDENTIFIER':
            self.consume()
            return Var(token.value)
        
        elif token.type == 'LPAREN':
            self.consume('LPAREN')
            expr = self.parse_expression()
            self.consume('RPAREN')
            return expr
        
        elif token.type == 'LBRACKET':
            return self.parse_list()
        
        else:
            raise SyntaxError(f"Unexpected token: {token}")
    
    def parse_list(self):
        """Parse list literals: [1, 2, 3] or []"""
        self.consume('LBRACKET')
        
        elements = []
        while self.current_token() and self.current_token().type != 'RBRACKET':
            elements.append(self.parse_expression())
            
            if self.current_token() and self.current_token().type == 'COMMA':
                self.consume('COMMA')
            elif self.current_token() and self.current_token().type != 'RBRACKET':
                raise SyntaxError("Expected ',' or ']' in list")
        
        self.consume('RBRACKET')
        return List(elements)
    
    def parse_pattern(self):
        """Parse patterns for match expressions"""
        return self.parse_pattern_cons()
    
    def parse_pattern_cons(self):
        """Parse cons patterns: head : tail"""
        head = self.parse_pattern_primary()
        
        if self.current_token() and self.current_token().type == 'CONS':
            self.consume('CONS')
            tail = self.parse_pattern_cons()  # Right associative
            return PatternCons(head, tail)
        
        return head
    
    def parse_pattern_primary(self):
        """Parse primary patterns"""
        token = self.current_token()
        
        if token.type == 'IDENTIFIER':
            self.consume()
            return PatternVar(token.value)
        elif token.type == 'WILDCARD':
            self.consume()
            return PatternWildcard()
        elif token.type == 'NUMBER':
            self.consume()
            return PatternLiteral(int(token.value))
        elif token.type == 'STRING':
            self.consume()
            value = token.value[1:-1].replace('\\"', '"').replace('\\\\', '\\')
            return PatternLiteral(value)
        elif token.type == 'TRUE':
            self.consume()
            return PatternLiteral(True)
        elif token.type == 'FALSE':
            self.consume()
            return PatternLiteral(False)
        elif token.type == 'LBRACKET':
            self.consume('LBRACKET')
            elements = []
            while self.current_token() and self.current_token().type != 'RBRACKET':
                elements.append(self.parse_pattern())
                if self.current_token() and self.current_token().type == 'COMMA':
                    self.consume('COMMA')
            self.consume('RBRACKET')
            return PatternList(elements)
        elif token.type == 'LPAREN':
            self.consume('LPAREN')
            pattern = self.parse_pattern()
            self.consume('RPAREN')
            return pattern
        else:
            raise SyntaxError(f"Unexpected pattern token: {token}")

def parse_lumi_file(filename):
    """Parse a lumi source file"""
    with open(filename, 'r') as f:
        content = f.read()
    
    lexer = Lexer(content)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()

def parse_lumi_string(source):
    """Parse lumi source code from string"""
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()
