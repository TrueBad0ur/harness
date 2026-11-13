"""Small arithmetic expression evaluator with no Python object access."""
import ast
import math
import operator


_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_CONSTANTS = {'e': math.e, 'pi': math.pi, 'tau': math.tau}
_FUNCTIONS = {name: getattr(math, name) for name in (
    'acos', 'asin', 'atan', 'ceil', 'cos', 'degrees', 'exp', 'fabs', 'floor',
    'log', 'log10', 'radians', 'sin', 'sqrt', 'tan',
)}


def calculate_expression(expression):
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 500:
        raise ValueError('Expression must contain 1–500 characters')
    tree = ast.parse(expression, mode='eval')
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError('Expression is too complex')

    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = node.value
        elif isinstance(node, ast.Name) and node.id in _CONSTANTS:
            value = _CONSTANTS[node.id]
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            value = _UNARY[type(node.op)](evaluate(node.operand))
        elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError('Exponent is too large')
            value = _BINARY[type(node.op)](left, right)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS \
                and not node.keywords and len(node.args) <= 2:
            value = _FUNCTIONS[node.func.id](*(evaluate(item) for item in node.args))
        else:
            raise ValueError('Only numbers, arithmetic operators and approved math functions are allowed')
        if type(value) not in (int, float) or abs(value) > 1e100 or (isinstance(value, float) and not math.isfinite(value)):
            raise ValueError('Result is outside the supported numeric range')
        return value

    return evaluate(tree.body)
