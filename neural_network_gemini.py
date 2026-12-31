from dataclasses import dataclass
import math
import random
from typing import Callable


@dataclass(frozen=True)
class Activation:
    """Pairs a layer-level activation function with its derivative for backpropagation.

    - forward(z_values) -> a_values:
        Applies the non-linearity to every neuron's raw weighted sum (z).
    - derivative(z_values, a_values) -> slopes:
        Returns da/dz for each neuron so backprop can multiply incoming blame by
        the local slope of the activation curve. Passing both z and a lets tanh
        reuse a (1 - a^2) while ReLU checks the sign of z (z > 0).
    """
    name: str
    forward: Callable[[list[float]], list[float]]
    derivative: Callable[[list[float], list[float]], list[float]]


# Built-in element-wise activations referenced by string name so future backends
# (e.g. NumPy) can accept the exact same configuration without passing Python lambdas.
ACTIVATIONS: dict[str, Activation] = {
    "tanh": Activation(
        name="tanh",
        forward=lambda zs: [math.tanh(z) for z in zs],
        derivative=lambda zs, a_vals: [1.0 - a * a for a in a_vals],
    ),
    "relu": Activation(
        name="relu",
        forward=lambda zs: [max(0.0, z) for z in zs],
        derivative=lambda zs, a_vals: [1.0 if z > 0.0 else 0.0 for z in zs],
    ),
    "linear": Activation(
        name="linear",
        forward=lambda zs: list(zs),
        derivative=lambda zs, a_vals: [1.0 for _ in zs],
    ),
}


def resolve_activation(activation: str | Activation | None) -> Activation:
    """Converts a string name, Activation object, or None (default: 'tanh') into an Activation."""
    if activation is None:
        return ACTIVATIONS["tanh"]
    if isinstance(activation, Activation):
        return activation
    if isinstance(activation, str):
        key = activation.lower()
        if key not in ACTIVATIONS:
            valid = ", ".join(sorted(ACTIVATIONS))
            raise ValueError(f"Unknown activation {activation!r}. Expected one of: {valid}")
        return ACTIVATIONS[key]
    raise TypeError(f"Expected activation name, Activation, or None; got {type(activation).__name__}")


class Neuron:
    def __init__(
        self,
        n_inputs: int,
        weight_func: Callable[[int], float] | None = None,
    ):
        """A single neuron holding one weight per input wire plus one bias.

        weight_func(n_inputs): initialization function for a single weight.
        Defaults to Gaussian noise with std = sqrt(1 / n_inputs) so the raw sum z
        starts with variance ~1 instead of saturating tanh at +/-1.
        """
        if n_inputs <= 0:
            raise ValueError("Neuron initialized with 0 or less inputs.")
        if weight_func is None:
            weight_func = lambda x: random.gauss(0.0, math.sqrt(1.0 / x))

        self.n_inputs = n_inputs
        self.weights = [weight_func(n_inputs) for _ in range(n_inputs)]
        self.bias = 0.0

        # Gradients computed during backward() and applied during apply_gradients().
        # Keeping computation separate from weight updates guarantees we never modify
        # a layer's weights before using them to pass blame backward to earlier layers.
        self.grad_weights = [0.0] * n_inputs
        self.grad_bias = 0.0

    def forward(self, inputs: list[float]) -> float:
        """Computes the raw pre-activation sum z = sum(w_i * x_i) + b."""
        if len(inputs) != self.n_inputs:
            raise ValueError("Forward pass inputs doesn't equal number of input lanes in neuron.")
        total = self.bias
        for weight, val in zip(self.weights, inputs):
            total += weight * val
        return total

    def apply_gradients(self, learning_rate: float) -> None:
        """Steps weights and bias downhill: param = param - lr * (dL/dparam)."""
        self.bias -= learning_rate * self.grad_bias
        for i in range(self.n_inputs):
            self.weights[i] -= learning_rate * self.grad_weights[i]


class Layer:
    def __init__(
        self,
        n_inputs: int,
        n_outputs: int,
        weight_func: Callable[[int], float] | None = None,
        activation: str | Activation | None = None,
    ):
        if n_inputs <= 0 or n_outputs <= 0:
            raise ValueError("Layer initialized with 0 or less inputs or outputs.")

        self.n_inputs = n_inputs
        self.n_outputs = n_outputs
        self.neurons = [Neuron(n_inputs, weight_func) for _ in range(n_outputs)]
        self.activation = resolve_activation(activation)

        # Cached values from the most recent forward() call, required by backward():
        # - last_inputs:  x entering this layer   (needed for dL/dw_ji = delta_j * x_i)
        # - last_z:       raw sums before phi(z)  (needed for derivatives like ReLU)
        # - last_outputs: activated outputs a     (needed for tanh derivative 1 - a^2)
        self.last_inputs: list[float] | None = None
        self.last_z: list[float] | None = None
        self.last_outputs: list[float] | None = None

    def forward(self, inputs: list[float]) -> list[float]:
        """Runs every neuron on inputs, applies the layer activation, and caches state."""
        if len(inputs) != self.n_inputs:
            raise ValueError("Forward pass inputs doesn't equal number of inputs in the layer.")

        # Store a shallow copy so external edits to the caller's list can't corrupt our cache.
        self.last_inputs = list(inputs)
        self.last_z = [neuron.forward(self.last_inputs) for neuron in self.neurons]
        self.last_outputs = self.activation.forward(self.last_z)
        return list(self.last_outputs)

    def backward(self, dL_doutputs: list[float]) -> list[float]:
        """Backpropagates blame (dL/da) through this layer.

        Computes and stores grad_weights and grad_bias on every neuron in this layer,
        then returns dL/dinputs (the blame to hand to the previous layer on the left).
        """
        if self.last_inputs is None or self.last_z is None or self.last_outputs is None:
            raise RuntimeError("Cannot call backward() before forward() has been run.")
        if len(dL_doutputs) != self.n_outputs:
            raise ValueError("Backward pass gradients don't match number of outputs in the layer.")

        # Step 1: Push blame backward through the activation function to get deltas (dL/dz).
        # By the chain rule: dL/dz_j = (dL/da_j) * (da_j/dz_j).
        slopes = self.activation.derivative(self.last_z, self.last_outputs)
        deltas = [grad_out * slope for grad_out, slope in zip(dL_doutputs, slopes)]

        # Step 2: Compute blame for each input entering this layer (dL/dx_i).
        # Because input x_i feeds into EVERY neuron j via wire neuron_j.weights[i],
        # its total blame is the sum of (weight * delta) across all neurons in this layer.
        # (In matrix notation, this exact double loop is W.T @ deltas!)
        dL_dinputs = [0.0] * self.n_inputs
        for neuron, delta in zip(self.neurons, deltas):
            for i in range(self.n_inputs):
                dL_dinputs[i] += neuron.weights[i] * delta

        # Step 3: Compute and store each neuron's bias and weight gradients.
        # Since z_j = sum(w_ji * x_i) + b_j:
        #   dz_j/db_j  = 1   ->  dL/db_j  = delta_j
        #   dz_j/dw_ji = x_i ->  dL/dw_ji = delta_j * x_i
        for neuron, delta in zip(self.neurons, deltas):
            neuron.grad_bias = delta
            neuron.grad_weights = [delta * x for x in self.last_inputs]

        return dL_dinputs

    def apply_gradients(self, learning_rate: float) -> None:
        """Applies stored gradients to every neuron in this layer."""
        for neuron in self.neurons:
            neuron.apply_gradients(learning_rate)


class NeuralNetwork:
    def __init__(
        self,
        layer_sizes: tuple[int, ...] | list[int],
        neuron_weight_init: Callable[[int], float] | None = None,
        activation: (
            str
            | Activation
            | list[str | Activation | None]
            | tuple[str | Activation | None, ...]
            | None
        ) = None,
    ):
        if len(layer_sizes) < 2:
            raise ValueError("Neural network initialized with less than 2 layers.")

        num_layers = len(layer_sizes) - 1

        # Normalize activation into one entry per layer (accepts None, a single name/Activation,
        # or a sequence with one activation per layer such as ["relu", "tanh"]).
        if isinstance(activation, (list, tuple)):
            if len(activation) != num_layers:
                raise ValueError("Neural network initialized with incorrect amount of activations.")
            activations = list(activation)
        else:
            activations = [activation] * num_layers

        self.layer_sizes = tuple(layer_sizes)
        self.layers = [
            Layer(in_size, out_size, neuron_weight_init, act)
            for in_size, out_size, act in zip(self.layer_sizes, self.layer_sizes[1:], activations)
        ]

    def forward(self, inputs: list[float]) -> list[float]:
        """Runs a forward pass from input layer through every layer to the final outputs."""
        if len(inputs) != self.layer_sizes[0]:
            raise ValueError("Forward pass inputs doesn't equal number of inputs in the first layer.")
        values = inputs
        for layer in self.layers:
            values = layer.forward(values)
        return values

    def backward(self, dL_doutputs: list[float]) -> list[float]:
        """Runs backpropagation from the output layer back to the input layer.

        Expects dL_doutputs = [dL/dy_0, dL/dy_1, ...] from the loss function.
        Stores gradients on every neuron without modifying weights yet, and returns dL/dinputs.
        """
        if len(dL_doutputs) != self.layer_sizes[-1]:
            raise ValueError("Backward pass gradients don't match number of network outputs.")
        grad = list(dL_doutputs)
        for layer in reversed(self.layers):
            grad = layer.backward(grad)
        return grad

    def apply_gradients(self, learning_rate: float) -> None:
        """Updates all weights and biases across every layer using stored gradients."""
        for layer in self.layers:
            layer.apply_gradients(learning_rate)

    def train_step(
        self,
        inputs: list[float],
        targets: list[float],
        learning_rate: float,
    ) -> float:
        """Performs one full supervised SGD step using 0.5 * sum((y - target)^2) loss.

        1. Forward pass to predict outputs y.
        2. Measure squared error loss and its output gradient dL/dy = y - target.
        3. Backpropagate gradients through all layers.
        4. Apply gradient descent updates.
        Returns the scalar loss before the update.
        """
        if len(targets) != self.layer_sizes[-1]:
            raise ValueError("Targets length doesn't match number of network outputs.")

        outputs = self.forward(inputs)
        loss = 0.5 * sum((y - t) ** 2 for y, t in zip(outputs, targets))
        dL_doutputs = [y - t for y, t in zip(outputs, targets)]

        self.backward(dL_doutputs)
        self.apply_gradients(learning_rate)
        return loss

    def get_weights(self) -> list[tuple[list[list[float]], list[float]]]:
        """Exports a deep copy of all parameters as [(weights_2d, biases_1d), ...] per layer.

        Useful for cloning networks in Neuroevolution and for loading the exact same
        starting weights into our NumPy backend to verify identical math.
        """
        exported: list[tuple[list[list[float]], list[float]]] = []
        for layer in self.layers:
            weights_2d = [list(neuron.weights) for neuron in layer.neurons]
            biases_1d = [neuron.bias for neuron in layer.neurons]
            exported.append((weights_2d, biases_1d))
        return exported

    def set_weights(self, params: list[tuple[list[list[float]], list[float]]]) -> None:
        """Imports parameters matching the format returned by get_weights()."""
        if len(params) != len(self.layers):
            raise ValueError(f"Expected parameters for {len(self.layers)} layers, got {len(params)}.")

        for layer_idx, (layer, (weights_2d, biases_1d)) in enumerate(zip(self.layers, params)):
            if len(weights_2d) != layer.n_outputs or len(biases_1d) != layer.n_outputs:
                raise ValueError(f"Layer {layer_idx}: expected {layer.n_outputs} neurons.")
            for neuron_idx, (neuron, w_row, b_val) in enumerate(zip(layer.neurons, weights_2d, biases_1d)):
                if len(w_row) != neuron.n_inputs:
                    raise ValueError(
                        f"Layer {layer_idx}, neuron {neuron_idx}: expected {neuron.n_inputs} weights, got {len(w_row)}."
                    )
                neuron.weights = [float(w) for w in w_row]
                neuron.bias = float(b_val)


def _compute_mse_loss(net: NeuralNetwork, x: list[float], targets: list[float]) -> float:
    outputs = net.forward(x)
    return 0.5 * sum((y - t) ** 2 for y, t in zip(outputs, targets))


def _run_gradient_check(net: NeuralNetwork, x: list[float], targets: list[float], eps: float = 1e-5) -> float:
    """Verifies analytic backprop gradients against two-sided finite differences.

    For every weight and bias w in the network:
        numerical_grad = (L(w + eps) - L(w - eps)) / (2 * eps)
    Returns the largest absolute error found across all parameters.
    """
    outputs = net.forward(x)
    net.backward([y - t for y, t in zip(outputs, targets)])

    # Snapshot analytic gradients before nudging weights (forward() only touches caches,
    # not grad_weights/grad_bias, but snapshotting keeps the test crystal clear).
    analytic_grads = [
        ([list(n.grad_weights) for n in layer.neurons], [n.grad_bias for n in layer.neurons])
        for layer in net.layers
    ]

    max_err = 0.0
    for layer, (layer_w_grads, layer_b_grads) in zip(net.layers, analytic_grads):
        for neuron, w_grads, b_grad in zip(layer.neurons, layer_w_grads, layer_b_grads):
            # Check every weight in this neuron
            for i in range(neuron.n_inputs):
                orig = neuron.weights[i]
                neuron.weights[i] = orig + eps
                loss_plus = _compute_mse_loss(net, x, targets)
                neuron.weights[i] = orig - eps
                loss_minus = _compute_mse_loss(net, x, targets)
                neuron.weights[i] = orig

                num_grad = (loss_plus - loss_minus) / (2.0 * eps)
                max_err = max(max_err, abs(num_grad - w_grads[i]))

            # Check this neuron's bias
            orig_b = neuron.bias
            neuron.bias = orig_b + eps
            loss_plus = _compute_mse_loss(net, x, targets)
            neuron.bias = orig_b - eps
            loss_minus = _compute_mse_loss(net, x, targets)
            neuron.bias = orig_b

            num_b_grad = (loss_plus - loss_minus) / (2.0 * eps)
            max_err = max(max_err, abs(num_b_grad - b_grad))

    return max_err


if __name__ == "__main__":
    random.seed(42)

    # ------------------------------------------------------------------
    # Test 1: Finite-difference gradient check (proves backprop is exact)
    # ------------------------------------------------------------------
    sample_x = [0.6, -0.3, 0.9]
    sample_t = [0.8, -0.4]

    tanh_net = NeuralNetwork((3, 4, 2), activation="tanh")
    tanh_err = _run_gradient_check(tanh_net, sample_x, sample_t)
    print(f"[Test 1a] Gradient check (tanh, 3->4->2):           max error = {tanh_err:.2e}")
    assert tanh_err < 1e-6, f"tanh gradient check failed: {tanh_err}"

    mixed_net = NeuralNetwork((3, 5, 2), activation=["relu", "linear"])
    mixed_err = _run_gradient_check(mixed_net, sample_x, sample_t)
    print(f"[Test 1b] Gradient check (relu + linear, 3->5->2):  max error = {mixed_err:.2e}")
    assert mixed_err < 1e-6, f"mixed activation gradient check failed: {mixed_err}"

    # ------------------------------------------------------------------
    # Test 2: Weight export/import produces identical forward outputs
    # ------------------------------------------------------------------
    cloned_net = NeuralNetwork((3, 4, 2), activation="tanh")
    cloned_net.set_weights(tanh_net.get_weights())
    assert cloned_net.forward(sample_x) == tanh_net.forward(sample_x)
    print("[Test 2]  get_weights() / set_weights() exact clone: PASSED")

    # ------------------------------------------------------------------
    # Test 3: Solve XOR from scratch (classic non-linear backprop proof)
    # ------------------------------------------------------------------
    xor_data = [
        ([0.0, 0.0], [0.0]),
        ([0.0, 1.0], [1.0]),
        ([1.0, 0.0], [1.0]),
        ([1.0, 1.0], [0.0]),
    ]

    xor_net = NeuralNetwork((2, 4, 1), activation="tanh")
    epochs = 4000
    lr = 0.05

    print("\n[Test 3]  Training XOR (2 -> 4 -> 1, tanh):")
    for epoch in range(1, epochs + 1):
        epoch_loss = 0.0
        for x, t in xor_data:
            epoch_loss += xor_net.train_step(x, t, lr)
        if epoch % 1000 == 0:
            print(f"  Epoch {epoch:4d} | total loss = {epoch_loss:.6f}")

    print("  Final XOR predictions:")
    for x, t in xor_data:
        pred = xor_net.forward(x)[0]
        print(f"    {x} -> {pred:+.4f}  (target {t[0]:.1f})")
        assert abs(pred - t[0]) < 0.1, f"XOR failed for {x}: got {pred}"

    print("\nAll checks passed!")
