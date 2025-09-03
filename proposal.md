# Lumi Type Classes Proposal

## Overview

This proposal introduces type classes (traits) to the Lumi programming language, following a pure functional approach similar to Haskell but with improved syntax. Type classes allow for constrained polymorphism while maintaining the functional programming paradigm.

## Design Philosophy

- **Pure Functional**: No object-oriented method syntax - traits are collections of standalone functions
- **Type Safety**: Compile-time guarantees that operations are only used on appropriate types
- **Clean Syntax**: Modern, readable syntax that improves on Haskell's verbosity
- **Composability**: Easy to combine and reason about trait constraints

## Syntax

### Trait Declaration

```haskell
trait Showable a where
    show :: a -> String

trait Eq a where
    eq :: a -> a -> Bool
    neq :: a -> a -> Bool
```

### Trait Implementation

```haskell
implement Showable Int where
    show x = intToString x

implement Showable Bool where  
    show True = "True"
    show False = "False"

implement Showable String where
    show s = s

-- Conditional implementation with constraints
implement Showable [a] where Showable a =>
    show xs = "[" ++ intercalate ", " (map show xs) ++ "]"
```

### Constrained Functions

```haskell
-- Function that works on any Showable type
display :: Showable a => a -> IO ()
display x = putStr (show x)

-- Function with multiple constraints
compare :: (Eq a, Showable a) => a -> a -> String
compare x y = if eq x y 
              then show x ++ " equals " ++ show y
              else show x ++ " does not equal " ++ show y
```

## Usage Examples

### Basic Usage

```haskell
-- These are regular function calls
result1 = show 42           -- "42"
result2 = show True         -- "True"  
result3 = show [1, 2, 3]    -- "[1, 2, 3]"

-- Works with custom types too
data Person = Person String Int

implement Showable Person where
    show (Person name age) = name ++ " (" ++ show age ++ ")"

john = Person "John" 30
result4 = show john         -- "John (30)"
```

### Generic Functions

```haskell
-- Generic equality check with display
checkEqual :: (Eq a, Showable a) => a -> a -> IO ()
checkEqual x y = do
    if eq x y
        then putStr (show x ++ " == " ++ show y)
        else putStr (show x ++ " /= " ++ show y)

-- Generic list operations
contains :: Eq a => a -> [a] -> Bool
contains x [] = False
contains x (y:ys) = eq x y || contains x ys
```

## Core Type Classes

### Showable
Enables conversion to string representation for display purposes.

```haskell
trait Showable a where
    show :: a -> String
```

**Built-in Implementations:**
- `Int`, `Bool`, `Char`, `String`
- `[a]` where `Showable a`
- Tuples where all elements are `Showable`

### Eq
Enables equality comparison between values of the same type.

```haskell
trait Eq a where
    eq :: a -> a -> Bool
    neq :: a -> a -> Bool
    -- Default implementation for neq
    neq x y = not (eq x y)
```

**Built-in Implementations:**
- `Int`, `Bool`, `Char`, `String`
- `[a]` where `Eq a`
- Tuples where all elements are `Eq`

### Ord
Enables ordering comparison (extends Eq).

```haskell
trait Ord a where Eq a =>
    lt :: a -> a -> Bool
    le :: a -> a -> Bool
    gt :: a -> a -> Bool
    ge :: a -> a -> Bool
    compare :: a -> a -> Ordering
```

## Implementation Strategy

### Type Inference Extension

The existing Hindley-Milner type inference system will be extended to:

1. **Track Constraints**: Types become `Set Constraint -> Type` instead of just `Type`
2. **Constraint Solving**: Resolve which implementations satisfy constraints
3. **Error Reporting**: Clear messages when constraints cannot be satisfied

### Example Type Inference

```haskell
-- Function definition
f x y = show (eq x y)

-- Inferred type
f :: (Eq a, Showable Bool) => a -> a -> String
-- Simplifies to: f :: (Eq a) => a -> a -> String
-- (since Bool is always Showable)
```

### Constraint Resolution

```haskell
-- At call site: f 42 43
-- 1. Infer: a = Int
-- 2. Check: Eq Int exists? Yes ✓
-- 3. Check: Showable Bool exists? Yes ✓ 
-- 4. Type check passes
```

## Benefits

1. **Type Safety**: Prevents runtime errors from unsupported operations
2. **Code Reuse**: Write generic functions that work across many types
3. **Extensibility**: Users can define custom traits and implementations
4. **Performance**: All constraint resolution happens at compile time
5. **Clarity**: Function signatures clearly show what operations are required

## Integration with Current System

This proposal builds naturally on the existing Hindley-Milner type inference system:

- **Parser Extension**: Add `trait` and `implement` keywords
- **AST Nodes**: Add trait definitions and implementations
- **Type System**: Extend to handle constrained types
- **Interpreter**: Resolve trait implementations at evaluation time

## Future Extensions

- **Default Implementations**: Allow traits to provide default function implementations
- **Associated Types**: Types that are determined by the trait implementation
- **Higher-Kinded Types**: Traits that work on type constructors (like `Functor`)
- **Derivable Traits**: Automatic implementation generation for simple cases

## Conclusion

Type classes provide a powerful way to achieve polymorphism while maintaining type safety and the functional programming paradigm. The proposed syntax is clean and modern while staying true to the mathematical foundations of type theory.
