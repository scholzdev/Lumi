#!/usr/bin/env python3

import sys
import os

# Add the lumi directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'lumi'))

from lark_parser import parse_lumi_string
from interpreter import eval_ast

def test_concat():
    """Test the ++ concatenation operator"""
    
    # Test string concatenation
    test_code = '''
    hello = "Hello"
    world = "World" 
    greeting = hello ++ " " ++ world
    '''
    
    print("Testing string concatenation...")
    ast = parse_lumi_string(test_code)
    result = eval_ast(ast)
    print(f"Result: {result}")
    
    # Test list concatenation
    test_code2 = '''
    list1 = [1, 2, 3]
    list2 = [4, 5, 6]
    combined = list1 ++ list2
    '''
    
    print("\nTesting list concatenation...")
    ast2 = parse_lumi_string(test_code2)
    result2 = eval_ast(ast2)
    print(f"Result: {result2}")

if __name__ == "__main__":
    test_concat()
