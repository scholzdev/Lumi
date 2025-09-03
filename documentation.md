# Lumi Programming Language Documentation

## Table of Contents

1. [Getting Started](#getting-started)
2. [Basic Syntax](#basic-syntax)
3. [Data Types](#data-types)
4. [Functions](#functions)
5. [Pattern Matching](#pattern-matching)
6. [Lists](#lists)
7. [Operators](#operators)
8. [Type System](#type-system)
9. [Modules](#modules)
10. [Built-in Functions](#built-in-functions)

## Getting Started

Lumi is a functional programming language with Hindley-Milner type inference. Create a `.lumi` file and run it with:

```bash
python -m lumi.main your_file.lumi
```

### Hello World

```haskell
module Main where

main x = "Hello, World!"
```

## Basic Syntax

### Comments
Comments are not yet implemented in the current version.

### Module Declaration
Every Lumi file starts with a module declaration:

```haskell
module MyModule where
-- your code here
```

### Function Definitions
Functions are defined using the `=` operator:

```haskell
-- Simple function
greet name = "Hello, " ++ name

-- Function with multiple parameters
add x y = x + y

-- Function with pattern matching
factorial 0 = 1
factorial n = n * factorial (n - 1)
```

## Data Types

### Primitive Types

#### Integers
```haskell
answer = 42
negative = -17
```

#### Booleans
```haskell
isTrue = True
isFalse = False
```

#### Characters
```haskell
letterA = 'a'
newline = '\n'
tab = '\t'
```

#### Strings
Strings are represented as lists of characters:

```haskell
greeting = "Hello"
empty = ""
multiChar = "abc"
```

### Lists
Lists contain elements of the same type:

```haskell
numbers = [1, 2, 3, 4, 5]
empty = []
strings = ["hello", "world"]
```

### Tuples
Fixed-size collections of potentially different types:

```haskell
point = (3, 4)
person = ("Alice", 25, True)
nested = ((1, 2), (3, 4))
```

## Functions

### Function Application
Functions are applied by placing arguments after the function name:

```haskell
result = add 5 3        -- result = 8
message = greet "Alice" -- message = "Hello, Alice"
```

### Partial Application
Functions can be partially applied:

```haskell
add x y = x + y
increment = add 1       -- partially applied function
result = increment 5    -- result = 6
```

### Higher-Order Functions
Functions can take other functions as arguments:

```haskell
apply f x = f x
double x = x * 2
result = apply double 5 -- result = 10
```

### Lambda Functions
Anonymous functions using backslash syntax:

```haskell
square = \x -> x * x
add = \x y -> x + y
result = (\x -> x + 1) 5 -- result = 6
```

## Pattern Matching

### Basic Pattern Matching
```haskell
-- Pattern matching on values
isZero 0 = True
isZero _ = False

-- Pattern matching on booleans
not True = False
not False = True
```

### List Pattern Matching
```haskell
-- Empty list
length [] = 0

-- Head and tail
length (x:xs) = 1 + length xs

-- Multiple elements
first (x:_) = x
second (_:x:_) = x
```

### Tuple Pattern Matching
```haskell
-- Extract from pairs
fst (x, _) = x
snd (_, y) = y

-- Extract from triples
firstName (name, _, _) = name
```

### Match Expressions
```haskell
describeList xs = match xs with
    | [] -> "Empty list"
    | [x] -> "Single element"
    | (x:y:_) -> "Multiple elements"
```

## Lists

### List Construction
```haskell
-- Literal syntax
numbers = [1, 2, 3]

-- Cons operator
numbers = 1 : 2 : 3 : []

-- Mixed construction
numbers = 0 : [1, 2, 3]
```

### List Operations
```haskell
-- Concatenation
combined = [1, 2] ++ [3, 4]  -- [1, 2, 3, 4]

-- Head and tail (built-in functions)
first = head [1, 2, 3]       -- 1
rest = tail [1, 2, 3]        -- [2, 3]

-- Length
len = length [1, 2, 3]       -- 3

-- Empty check
isEmpty = null []            -- True
```

## Operators

### Arithmetic Operators
```haskell
addition = 5 + 3        -- 8
subtraction = 10 - 4    -- 6
multiplication = 6 * 7  -- 42
division = 15 / 3       -- 5 (integer division)
```

### Comparison Operators
```haskell
equal = 5 == 5          -- True
notEqual = 5 /= 3       -- True
lessThan = 3 < 5        -- True
greaterThan = 7 > 2     -- True
lessEqual = 4 <= 4      -- True
greaterEqual = 8 >= 6   -- True
```

### Boolean Operators
```haskell
andOp = True && False   -- False
orOp = True || False    -- True
```

### List Operators
```haskell
-- Cons (prepend)
list = 1 : [2, 3]       -- [1, 2, 3]

-- Concatenation
combined = [1, 2] ++ [3, 4] -- [1, 2, 3, 4]
```

### String Operations
Strings are lists of characters, so list operations work:

```haskell
-- String concatenation
greeting = "Hello" ++ " " ++ "World"  -- "Hello World"

-- String as character list
chars = ['h', 'i']
```

## Type System

### Type Inference
Lumi uses Hindley-Milner type inference - you don't need to write types:

```haskell
-- Type inferred as: Int -> Int
increment x = x + 1

-- Type inferred as: a -> [a] -> [a]
prepend x xs = x : xs
```

### Type Signatures (Optional)
You can optionally specify types:

```haskell
add :: Int -> Int -> Int
add x y = x + y

length :: [a] -> Int
length [] = 0
length (_:xs) = 1 + length xs
```

### Polymorphic Types
Functions can work with any type:

```haskell
-- Works with any type 'a'
identity x = x

-- Works with lists of any type
head (x:_) = x
```

### Type Inspection
Use the `type` function to see inferred types:

```haskell
main x = type identity  -- Shows: a -> a
```

## Modules

### Module Declaration
```haskell
module MyModule where

-- Module contents
helper x = x + 1
main x = helper 5
```

### Imports
```haskell
module Main where

import MyModule

result = helper 10  -- Uses helper from MyModule
```

### Prelude Modules
Lumi automatically imports standard modules:
- `List` - list manipulation functions
- `Math` - mathematical functions  
- `String` - string processing functions

## Built-in Functions

### List Functions
```haskell
-- Get first element
head [1, 2, 3]          -- 1

-- Get all but first element  
tail [1, 2, 3]          -- [2, 3]

-- Check if list is empty
null []                 -- True
null [1, 2]            -- False

-- Get list length
length [1, 2, 3]       -- 3
```

### Character Functions
```haskell
-- Character to ASCII code
ord 'A'                -- 65

-- ASCII code to character  
chr 65                 -- 'A'

-- Check if character is digit
isDigit '5'            -- True
isDigit 'a'            -- False

-- Check if character is letter
isAlpha 'a'            -- True
isAlpha '5'            -- False

-- Check if character is alphanumeric
isAlphaNum 'a'         -- True
isAlphaNum '5'         -- True
isAlphaNum '!'         -- False

-- Check if character is uppercase
isUpper 'A'            -- True
isUpper 'a'            -- False

-- Check if character is lowercase  
isLower 'a'            -- True
isLower 'A'            -- False

-- Convert to uppercase
toUpper 'a'            -- 'A'

-- Convert to lowercase
toLower 'A'            -- 'a'
```

### I/O Functions
```haskell
-- Print a string (for lists of characters)
putStr "Hello"

-- Print with newline
putStrLn "Hello"
```

### Type Inspection
```haskell
-- Get the type of an expression
type someFunction      -- Shows the inferred type
```

## Complete Examples

### Factorial Function
```haskell
module Factorial where

factorial :: Int -> Int
factorial 0 = 1
factorial n = n * factorial (n - 1)

main x = factorial 5    -- 120
```

### List Processing
```haskell
module ListExample where

-- Sum all elements in a list
sum [] = 0
sum (x:xs) = x + sum xs

-- Map a function over a list
map f [] = []
map f (x:xs) = f x : map f xs

-- Filter elements that satisfy a predicate
filter p [] = []
filter p (x:xs) = if p x 
                  then x : filter p xs
                  else filter p xs

main x = sum [1, 2, 3, 4, 5]  -- 15
```

### String Processing
```haskell
module StringExample where

-- Reverse a string
reverse [] = []
reverse (x:xs) = reverse xs ++ [x]

-- Check if string is palindrome
isPalindrome s = s == reverse s

main x = isPalindrome "racecar"  -- True
```

### Pattern Matching Example
```haskell
module PatternExample where

-- Describe a list
describe xs = match xs with
    | [] -> "Empty"
    | [x] -> "Single: " ++ show x
    | [x, y] -> "Pair: " ++ show x ++ ", " ++ show y
    | _ -> "Multiple elements"

main x = describe [1, 2]  -- "Pair: 1, 2"
```

## Running Lumi Programs

### Command Line
```bash
# Run a Lumi file
python -m lumi.main myprogram.lumi

# Start interactive REPL
python -m lumi.main
```

### Program Structure
A typical Lumi program:

```haskell
module Main where

-- Helper functions
helper x = x * 2

-- Main function (entry point)
main x = helper 21  -- Result: 42
```

The `main` function is automatically executed when the program runs.
