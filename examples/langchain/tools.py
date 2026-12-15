
import math
from simpleeval import SimpleEval
import sympy as sp
from typing import Literal
from pint import UnitRegistry
from langchain.tools import tool
from langchain_tavily import TavilySearch
from dotenv import load_dotenv

load_dotenv()

# =========================================================
# 1. WEB SEARCH TOOL
# =========================================================

web_search = TavilySearch(
    max_results=5,
    topic="general",
    search_depth="basic",
)


# =========================================================
# 2. INTEGRAL CALCULATOR TOOL
# =========================================================

@tool
def integral_calculator(
    expression: str,
    variable: str = "x",
    lower_bound: str = None,
    upper_bound: str = None,
):
    """
    Calculate an indefinite or definite symbolic integral.

    Examples:
    - expression="x**2", variable="x"
    - expression="sin(x)", variable="x"
    - expression="x**2", variable="x",
      lower_bound="0", upper_bound="2"

    Provide BOTH bounds for a definite integral.
    Leave both bounds empty for an indefinite integral.
    Use ** for powers and * for multiplication.
    """

    if len(expression) > 300:
        return "Error: Expression is too long."

    if (lower_bound is None) != (upper_bound is None):
        return "Error: Provide both integration bounds, or neither."

    try:
        x = sp.Symbol(variable)

        allowed_functions = {
            "sin": sp.sin,
            "cos": sp.cos,
            "tan": sp.tan,
            "asin": sp.asin,
            "acos": sp.acos,
            "atan": sp.atan,
            "sqrt": sp.sqrt,
            "exp": sp.exp,
            "log": sp.log,
            "ln": sp.log,
            "pi": sp.pi,
            "E": sp.E,
        }

        local_symbols = dict(allowed_functions)
        local_symbols[variable] = x

        expr = sp.sympify(expression, locals=local_symbols)

        if lower_bound is None:
            result = sp.integrate(expr, x)
            return f"Indefinite integral: {result} + C"

        lower = sp.sympify(lower_bound, locals=local_symbols)
        upper = sp.sympify(upper_bound, locals=local_symbols)

        result = sp.integrate(expr, (x, lower, upper))

        return f"Definite integral: {result} = {sp.N(result)}"

    except Exception as error:
        return f"Integration error: {error}"


# =========================================================
# 3. UNIT CONVERTER TOOL
# =========================================================

unit_registry = UnitRegistry()


@tool
def unit_converter(
    value: float,
    from_unit: str,
    to_unit: str,
):
    """
    Convert a numerical value from one unit to another.

    Examples:
    - value=10, from_unit="meter", to_unit="foot"
    - value=25, from_unit="degC", to_unit="degF"
    - value=5, from_unit="kilogram", to_unit="pound"
    - value=100, from_unit="kilometer/hour",
      to_unit="meter/second"

    Use standard Pint unit names.
    """

    try:
        quantity = unit_registry.Quantity(value, from_unit)
        converted = quantity.to(to_unit)

        return (
            f"{value} {from_unit} = "
            f"{converted.magnitude:.8g} {to_unit}"
        )

    except Exception as error:
        return f"Conversion error: {error}"

@tool
def scientific_calculator(
    expression: str,
    angle_unit: Literal["degrees", "radians"] = "radians"
):
    """Evaluate scientific mathematical expressions."""

    if len(expression) > 300:
        return "Calculation error: expression is too long."

    if angle_unit == "degrees":
        sin = lambda x: math.sin(math.radians(x))
        cos = lambda x: math.cos(math.radians(x))
        tan = lambda x: math.tan(math.radians(x))

        asin = lambda x: math.degrees(math.asin(x))
        acos = lambda x: math.degrees(math.acos(x))
        atan = lambda x: math.degrees(math.atan(x))
    else:
        sin, cos, tan = math.sin, math.cos, math.tan
        asin, acos, atan = math.asin, math.acos, math.atan

    functions = {
        "sin": sin,
        "cos": cos,
        "tan": tan,
        "asin": asin,
        "acos": acos,
        "atan": atan,
        "sqrt": math.sqrt,
        "exp": math.exp,
        "ln": math.log,
        "log": math.log10,
        "log10": math.log10,
        "abs": abs,
        "factorial": math.factorial,
        "ceil": math.ceil,
        "floor": math.floor,
    }

    constants = {
        "pi": math.pi,
        "e": math.e,
        "tau": math.tau,
    }

    try:
        evaluator = SimpleEval(
            functions=functions,
            names=constants
        )

        evaluator.max_power = 100

        result = evaluator.eval(expression)

        if isinstance(result, bool) or not isinstance(result, (int, float)):
            raise ValueError("Expression must produce a numeric result.")

        if isinstance(result, float) and not math.isfinite(result):
            raise ValueError("Result is outside the supported numerical range.")

        return result

    except Exception as error:
        return f"Calculation error: {error}"


# =========================================================
# EXPORT ALL TOOLS
# =========================================================



TOOLS = [
    scientific_calculator,
    web_search,
    integral_calculator,
    unit_converter,
]