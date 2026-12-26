import random
import math
from typing import Callable

class Neuron:
    def __init__(
        self,
        n_inputs: int,
        weight_func: Callable[[int], float] | None = None
            ):
        """weight_func(n_inputs): initialization function of weights
        with one parameter, which is the the number of inputs."""
        if n_inputs <= 0:
            raise ValueError("Neuron initialized with 0 or less inputs.")
        if weight_func is None:
            weight_func = lambda x: random.gauss(0.0, math.sqrt(1.0 / x))


        self.n_inputs = n_inputs
        self.weights = [weight_func(n_inputs) for _ in range(n_inputs)]
        self.bias = 0.0

    def forward(self, inputs: list[float]) -> float:
        if len(inputs) != self.n_inputs:
            raise ValueError("Forward pass inputs doesn't equal number of input lanes in neuron.")
        total = self.bias
        for weight, val in zip(self.weights, inputs):
            total += weight * val
        return total

class Layer:
    def __init__(
        self,
        n_inputs: int,
        n_outputs: int,
        weight_func: Callable[[int], float] | None = None,
        activation_func: Callable[[list[float]], list[float]] | None = None
            ):
        if n_inputs <= 0 or n_outputs <= 0:
            raise ValueError("Layer initialized with 0 or less inputs or outputs")
        
        self.n_inputs = n_inputs
        self.n_outputs = n_outputs
        self.neurons = [Neuron(n_inputs, weight_func) for _ in range(n_outputs)]
        self.activation_func = activation_func
        if self.activation_func is None:
            self.activation_func = activation_func = self._default_activation

    def forward(self, inputs: list[float]) -> list[float]:
        if len(inputs) != self.n_inputs:
            raise ValueError("Forward pass inputs doesn't equal number of inputs in the layer.")
        return self.activation_func([neuron.forward(inputs) for neuron in self.neurons])

    @staticmethod
    def _default_activation(ins: list[float]) -> list[float]:
        return [math.tanh(x) for x in ins]

class NeuralNetwork:
    def __init__(
        self,
        layer_sizes: tuple[int, ...],
        neuron_weight_init: Callable[[int], float] | None = None,
        activation_func: Callable[[list[float]], list[float]] | list[Callable[[list[float]], list[float]]] | None = None
            ):
        if len(layer_sizes) < 2:
            raise ValueError("Neural network initialized with less than 2 layers.")
        if activation_func is not None:
            if isinstance(activation_func, (list, tuple)):
                if len(activation_func) != (len(layer_sizes)-1):
                    raise ValueError("Neural network initialized with incorrect amount of activation functions")
        if not isinstance(activation_func, (list, tuple)):
            activation_func = [activation_func] * (len(layer_sizes)-1)
        self.layer_sizes = tuple(layer_sizes)
        self.layers = [Layer(in_size, out_size, neuron_weight_init, af) for in_size, out_size, af in zip(self.layer_sizes, self.layer_sizes[1:], activation_func)]

    def forward(self, inputs: list[float]) -> list[float]:
        if len(inputs) != self.layer_sizes[0]:
            raise ValueError("Forward pass inputs doesn't equal number of inputs in the first layer.")
        values = inputs
        for layer in self.layers:
            values = layer.forward(values)
        return values

if __name__ == "__main__":
    network = NeuralNetwork((8, 10, 2))
    result = network.forward([0.8, 0.7, 0.9, 1.0, 0.9, 0.7, 0.8, 0.5])
    print(result)