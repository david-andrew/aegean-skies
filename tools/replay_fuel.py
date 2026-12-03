"""Compare a preflight estimate with the change in the simulated aircraft's tank."""


def fuel_accuracy(estimate: float, departure: float, arrival: float) -> tuple[bool, str]:
    burn = departure - arrival
    error = abs(estimate - burn)
    # Working in to a quay or gliding the circuit can move a short trip by half a litre.
    # On longer trips hold the reckoning to 15% of the fuel actually used.
    tolerance = max(0.5, 0.15 * burn)
    return (estimate > 0 and burn > 0 and error <= tolerance,
            f"estimated {estimate:.2f} L, burned {burn:.3f} L, difference {error:.3f} L "
            f"(allowed {tolerance:.3f} L)")
