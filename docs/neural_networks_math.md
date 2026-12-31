# The Math Behind Neural Networks (From First Principles)

This guide explains the mathematics behind feedforward neural networks — and **why every technique actually works** — using our 2D racer's `8 → 10 → 2` network (7 raycast sensors + normalized speed → throttle, steering) as the running example.

Throughout this document, we use **explicit 2D column vectors** (e.g., `(8, 1)` instead of 1D shorthand `(8,)`), so every matrix multiplication strictly obeys the standard rule:

$$(m \times k) \;@\; (k \times n) \;\longrightarrow\; (m \times n)$$

---

## 1. What a Neural Network Actually Is

A neural network is a **parameterized mathematical function**:

$$\mathbf{y} = f_{\theta}(\mathbf{x})$$

- **$\mathbf{x}$ (input vector, shape `(8, 1)`):** A column of numbers describing what the car currently sees (`[ray_0, ..., ray_6, speed / MAX_SPEED]`).
- **$\mathbf{y}$ (output vector, shape `(2, 1)`):** The driving decision (`[throttle, steering]`), each in `(-1, 1)`.
- **$\theta$ (parameters):** Every tunable number inside the network's weight matrices and bias vectors ($W_1, \mathbf{b}_1, W_2, \mathbf{b}_2$).

In a rule-based controller like `TestController`, **you** hand-write `if` statements mapping $\mathbf{x} \to \mathbf{y}$. In a neural network, the formula $f_\theta$ stays fixed, and **learning** means finding a set of numbers $\theta$ that makes $f_\theta(\mathbf{x})$ drive well.

---

## 2. Anatomy of a Single Neuron: Many Inputs, Weighted Wires, One Output

A very common misconception is picturing a neuron as having 1 input and doing $f(x + w)$. In reality:

- The **input circles** in neural network diagrams aren't computing neurons — they are just **sockets** holding raw input values (`x_0, ..., x_7`).
- Each **hidden or output neuron** listens to **every** node in the previous layer, combines all those incoming signals into one number $z$, runs an activation function $\phi(z)$, and broadcasts that **single output number** forward to the next layer.
- **Weights live on the incoming wires** (one weight per input), while the **bias $b$ lives inside the neuron**.

```text
  Input Sockets                  Weighted Wires          Inside ONE Neuron
  ─────────────                  ──────────────          ─────────────────
  x0 (left ray)   ──────────────  * w0  ───┐
  x1 (front ray)  ──────────────  * w1  ───┼──► [ SUM  +  bias b ] ──► φ(z) ──► 1 output
  x2 (right ray)  ──────────────  * w2  ───┘                                     (sent to next layer)
```

In formula form, for a neuron receiving $n$ inputs:

$$z = w_0 x_0 + w_1 x_1 + \dots + w_{n-1} x_{n-1} + b = \sum_{i=0}^{n-1} w_i x_i + b$$

$$a = \phi(z)$$

### Why Weights *Multiply* (`w * x`) Instead of Adding (`x + w`)

Suppose a neuron tried to add its weights instead: $\phi((x_0 + w_0) + (x_1 + w_1) + (x_2 + w_2))$.
Rearrange the addition:

$$(x_0 + w_0) + (x_1 + w_1) + (x_2 + w_2) = (x_0 + x_1 + x_2) + \underbrace{(w_0 + w_1 + w_2)}_{\text{just ONE constant!}}$$

All the weights collapse into a single number — the neuron could **never** tell `left ray`, `right ray`, and `speed` apart!

Multiplying each input by its own weight (`w_i * x_i`) gives every incoming wire an independent **volume + polarity knob**:
- **$w_i = 0$:** Mute this input (*"ignore the far-left ray"*).
- **$w_i > 0$:** Amplify it positively (*"react strongly when this ray is large"*).
- **$w_i < 0$:** Invert it (*"when the right wall is close, push steering negative / left"*).

### Why the Dot Product Works (Geometric Intuition)

The weighted sum $\sum w_i x_i$ is called the **dot product** $\mathbf{w} \cdot \mathbf{x}$ of two same-length vectors:
- **Inputs:** Two vectors of length $n$.
- **Output:** **One single scalar number**.

For example, with $\mathbf{w} = [2, 3, 4]$ and $\mathbf{x} = [10, 0, -1]$:

$$\mathbf{w} \cdot \mathbf{x} = (2 \times 10) + (3 \times 0) + (4 \times -1) = 20 + 0 - 4 = 16$$

*(In NumPy, `*` multiplies element-wise without summing `[20, 0, -4]`, while `@` multiplies **and** sums.)*

Geometrically, the dot product equals:

$$\mathbf{w} \cdot \mathbf{x} = \|\mathbf{w}\|\,\|\mathbf{x}\|\,\cos\alpha$$

where $\alpha$ is the angle between $\mathbf{w}$ and $\mathbf{x}$:
- Same direction ($\alpha \approx 0^\circ$) → $\cos\alpha \approx +1$ → **large positive score**.
- Perpendicular ($\alpha = 90^\circ$) → $\cos\alpha = 0$ → **zero score** (ignored).
- Opposite direction ($\alpha \approx 180^\circ$) → $\cos\alpha \approx -1$ → **large negative score**.

So a neuron's weight vector $\mathbf{w}$ acts as a **learned pattern template**: the dot product measures *"how closely does the current sensor snapshot match the pattern this neuron is looking for?"* The equation $\mathbf{w} \cdot \mathbf{x} + b = 0$ defines a **hyperplane** (a line in 2D, a plane in 3D) splitting input space into positive and negative halves.

### Why the Bias $b$ Is Necessary

The bias `+ b` does the additive shifting job. Without it ($\mathbf{w} \cdot \mathbf{x} = 0$), inputting $\mathbf{x} = \mathbf{0}$ always outputs `0`, forcing the decision boundary to pass through the origin (like $y = mx$ vs. $y = mx + b$).

Adding $b$ lets a neuron shift its trigger threshold anywhere — for example, outputting positive throttle **by default** at the start line ($b > 0$) until a sensor ray drops low enough to pull the sum negative.

---

## 3. From Dot Products to Matrix Multiplication (`W @ x + b`)

A layer with $n_{\text{in}}$ inputs and $n_{\text{out}}$ neurons simply runs $n_{\text{out}}$ independent neurons on the **same** input column vector $\mathbf{x}$ of shape $(n_{\text{in}}, 1)$.

### How Matrix Multiplication Relates to the Dot Product

They are not two unrelated operations — **matrix multiplication is literally doing many dot products at once**. Every entry `(row j, col c)` of $A @ B$ is the dot product of **row $j$ of $A$** with **column $c$ of $B$**.

Suppose we have $n_{\text{in}} = 3$ inputs $\mathbf{x}$ of shape `(3, 1)` feeding into $n_{\text{out}} = 2$ neurons:
- **Neuron 0:** $z_0 = w_{0,0} x_0 + w_{0,1} x_1 + w_{0,2} x_2 + b_0$
- **Neuron 1:** $z_1 = w_{1,0} x_0 + w_{1,1} x_1 + w_{1,2} x_2 + b_1$

In Python, that's a nested loop:
```python
z = [[0.0], [0.0]]
for j in range(2):              # each neuron j
    for i in range(3):          # each input i
        z[j][0] += W[j][i] * x[i][0]
    z[j][0] += b[j][0]
```

Now pack Neuron 0's weights into **row 0** and Neuron 1's weights into **row 1** of a `(2, 3)` matrix $W$:

$$\underbrace{\begin{bmatrix} w_{0,0} & w_{0,1} & w_{0,2} \\ w_{1,0} & w_{1,1} & w_{1,2} \end{bmatrix}}_{W\;(2 \times 3)} \underbrace{\begin{bmatrix} x_0 \\ x_1 \\ x_2 \end{bmatrix}}_{\mathbf{x}\;(3 \times 1)} + \underbrace{\begin{bmatrix} b_0 \\ b_1 \end{bmatrix}}_{\mathbf{b}\;(2 \times 1)} = \underbrace{\begin{bmatrix} w_{0,0} x_0 + w_{0,1} x_1 + w_{0,2} x_2 + b_0 \\ w_{1,0} x_0 + w_{1,1} x_1 + w_{1,2} x_2 + b_1 \end{bmatrix}}_{\mathbf{z}\;(2 \times 1)}$$

Check the dimensions: `(2 × 3) @ (3 × 1) → (2 × 1)`.
- Row `j` of $W$ dotted with column $\mathbf{x}$ gives Neuron `j`'s exact weighted sum!
- Adding `b` of shape `(2, 1)` adds each neuron's bias.
- `np.tanh(...)` applies the activation function to every entry at once:

```python
a = np.tanh(W @ x + b)
```

### Our Full Racer Network (`8 → 10 → 2`) in Explicit 2D Shapes

```text
Layer 1:  W1 (10, 8)  @  x (8, 1)   +  b1 (10, 1)  ──►  np.tanh  ──►  h (10, 1)
                 └── match: 8 ──┘

Layer 2:  W2 (2, 10)  @  h (10, 1)  +  b2 (2, 1)   ──►  np.tanh  ──►  y (2, 1)
                 └── match: 10 ──┘
```

- **Row `j` of `W1`** (`W1[j, :]`) holds all 8 incoming weights for hidden neuron `j`.
- **Column `j` of `W2`** (`W2[:, j]`) holds the 2 outgoing weights leaving hidden neuron `j` toward `throttle` and `steering`.
- **Batching $N$ cars at once:** Stack $N$ cars side-by-side as columns into a matrix $X$ of shape `(8, N)`. Then `W1 (10, 8) @ X (8, N) + b1 (10, 1)` produces `(10, N)` — NumPy broadcasting automatically adds the `(10, 1)` bias column to all $N$ car columns, and each car column stays completely independent!

> **Note on other ML tutorials (`x @ W` and 1D `(8,)`):**
> Many libraries (PyTorch/TensorFlow) write the **transpose** of this convention using row vectors: `x (1, 8) @ W1 (8, 10) + b1 (1, 10) → (1, 10)`. Both compute the exact same numbers (`W` is simply transposed). NumPy also allows flat 1D arrays like `(8,)` by temporarily pretending they are `(1, 8)` on the left or `(8, 1)` on the right and stripping the `1` afterward. Using explicit 2D column vectors `(8, 1)` keeps all shapes strictly compliant with `(m × k) @ (k × n) → (m × n)`, prevents accidental broadcasting bugs, and makes transposes (`.T`) behave predictably.

### Geometric View of a Layer

Linearly, $W_1 \mathbf{x} + \mathbf{b}_1$ transforms the 8D sensor vector into a 10D space via a **linear transformation** (rotation, stretching, shearing, projection) followed by a **translation** (`+ b_1`).

---

## 4. Activation Functions — Why Non-Linearity Is Mandatory

Why put $\tanh$ or ReLU between layers at all instead of chaining `W2 @ (W1 @ x + b1) + b2` directly?

### Proof: Linear Layers Collapse Into One Layer

Suppose we remove the activation function between Layer 1 and Layer 2:

$$\mathbf{h} = W_1 \mathbf{x} + \mathbf{b}_1 \qquad (10 \times 1)$$
$$\mathbf{y} = W_2 \mathbf{h} + \mathbf{b}_2 \qquad (2 \times 1)$$

Substitute $\mathbf{h}$ into the second equation and distribute $W_2$:

$$\mathbf{y} = W_2 (W_1 \mathbf{x} + \mathbf{b}_1) + \mathbf{b}_2 = \underbrace{(W_2 W_1)}_{W_{\text{eff}}\;(2 \times 8)} \mathbf{x} + \underbrace{(W_2 \mathbf{b}_1 + \mathbf{b}_2)}_{\mathbf{b}_{\text{eff}}\;(2 \times 1)}$$

Because $(2 \times 10) @ (10 \times 8)$ collapses into a single `(2, 8)` matrix $W_{\text{eff}}$, and $W_2 \mathbf{b}_1 + \mathbf{b}_2$ collapses into a single `(2, 1)` vector $\mathbf{b}_{\text{eff}}$:

**A 2-layer (or 100-layer!) linear network has the exact same expressive power as a single 1-layer linear equation.**

A single linear equation can only assign one fixed weight per sensor — it **cannot** represent conditional combinations like:
- *"If the front ray is short **AND** speed is high, brake hard; if speed is already low, keep light throttle."*
- The classic **XOR** function (no single straight line can separate `(0,0), (1,1)` from `(0,1), (1,0)`).

### Why a Curved Activation Unlocks Arbitrary Functions (Universal Approximation Intuition)

Think in 1D first:
1. One $\tanh(w x + b)$ neuron draws a smooth **S-shaped step** whose position is controlled by $b$ and steepness by $w$.
2. Subtracting two shifted S-curves, $\tanh(w x + b_1) - \tanh(w x + b_2)$, creates a **localized bump** (high on one interval, ~0 elsewhere).
3. Layer 2 takes a weighted sum of many bumps of different widths and heights — letting it approximate **any continuous function** arbitrarily closely (like approximating a curve with thin rectangles in calculus!).

In 8D sensor space, Layer 1 folds and warps space along 10 learned boundaries so complex driving situations become linearly separable for Layer 2.

### Common Activation Functions & Why Each Is Used

| Function | Formula | Output Range | Derivative $\phi'(z)$ | Why / When It Works Best |
| :--- | :--- | :--- | :--- | :--- |
| **$\tanh$** | $\dfrac{e^z - e^{-z}}{e^z + e^{-z}}$ | $(-1, 1)$ | $1 - \tanh^2(z)$ | **Zero-centered** and naturally bounded to `(-1, 1)`. Ideal for continuous control (`throttle`, `steering`) and compact neuroevolution networks. Can **saturate** if $\|z\| > 3$ (slope $\to 0$). |
| **Sigmoid ($\sigma$)** | $\dfrac{1}{1 + e^{-z}}$ | $(0, 1)$ | $\sigma(z)(1 - \sigma(z))$ | Interpretable as a **probability** (0% to 100%). Avoided in hidden layers because always-positive outputs skew gradient updates to zig-zag. |
| **ReLU** | $\max(0, z)$ | $[0, \infty)$ | $1$ if $z > 0$, else $0$ | **No saturation for $z > 0$** (slope stays `1`), so gradients flow cleanly through deep networks. Fast to compute. Downside: **dying ReLU** if a neuron gets stuck at $z < 0$ for all inputs. |
| **Softmax** | $\dfrac{e^{z_k}}{\sum_j e^{z_j}}$ | $(0, 1)$, sums to $1$ | *(Jacobian)* | Used on **discrete action outputs** (e.g., `[left, straight, right]` in Policy Gradient / REINFORCE). Exponentiating forces all values positive, dividing by the sum makes them sum to `1` (valid probabilities), and `exp` smoothly amplifies the largest score while staying differentiable. |

---

## 5. Input Normalization (Feature Scaling)

Our car's raw state has mismatched scales:
- 7 sensor rays: $[0.0, 1.0]$
- `car.speed`: $[0.0, 10.0]$

We divide `car.speed / car.MAX_SPEED` so **all 8 inputs live in $[0.0, 1.0]$**.

### Why Normalization Works (and What Breaks Without It)

Look at one neuron's weighted sum:

$$z = w_0 r_0 + \dots + w_6 r_6 + w_7 \cdot \text{speed} + b$$

If `speed` reaches `10` while every ray $r_i \le 1$:
1. **Saturation hijacking:** Even a normal random weight $w_7 = 0.5$ contributes $0.5 \times 10 = 5.0$, pushing $\tanh(z) \approx 0.9999$ and drowning out all 7 distance sensors.
2. **Stretched optimization landscape:** Nudging $w_7$ by `0.1` shifts $z$ by `1.0`, while nudging a sensor weight $w_0$ by `0.1` shifts $z$ by at most `0.1`.
   - In **Neuroevolution**, one mutation step size $\sigma$ is simultaneously 10× too huge for $w_7$ and 10× too small for the sensor weights.
   - In **Gradient Descent**, the loss valley becomes a narrow canyon, causing oscillation along $w_7$ or slow crawling along the rays.

Matching all input ranges keeps the optimization landscape roughly **round**, so one mutation strength or learning rate works evenly across every weight.

---

## 6. Weight Initialization: Why $\sqrt{1 / n_{\text{in}}}$ Scaling Works

We cannot start all weights at `0` — if every neuron had identical weights, all 10 hidden neurons would output identical numbers forever (**symmetry trap**). Instead we draw random Gaussian weights $w \sim \mathcal{N}(0, \sigma^2)$.

### Proof From Variance Addition

Suppose a neuron receives $n_{\text{in}}$ independent inputs $x_i$ with mean $0$ and variance $\approx 1$, and independent weights $w_i$ with mean $0$ and variance $\sigma^2$ ($b = 0$).

For independent zero-mean variables, $\text{Var}(w_i x_i) = \sigma^2 \cdot 1$, and variances of independent terms add:

$$\text{Var}(z) = \text{Var}\!\left(\sum_{i=0}^{n_{\text{in}}-1} w_i x_i\right) = \sum_{i=0}^{n_{\text{in}}-1} \text{Var}(w_i x_i) = n_{\text{in}} \cdot \sigma^2$$

Compare two choices of $\sigma$:
- **Naive ($\sigma = 1$):** If $n_{\text{in}} = 100$, $\text{Var}(z) = 100 \implies \text{std}(z) = 10$. Typical $z$ values land around $\pm 10$, where $\tanh(\pm 10) \approx \pm 0.999999996$ — nearly every neuron starts **saturated** (pinned at `-1` or `+1`, unresponsive to sensor changes).
- **Scaled ($\sigma = \sqrt{1 / n_{\text{in}}}$):**
  $$\text{Var}(z) = n_{\text{in}} \cdot \left(\sqrt{\frac{1}{n_{\text{in}}}}\right)^2 = n_{\text{in}} \cdot \frac{1}{n_{\text{in}}} = 1$$
  Regardless of layer width, $z$ has standard deviation $\approx 1$, landing inside the active, curved region of $\tanh$ (`[-2, +2]`) where small input changes smoothly steer the car!

*(Variants: **Xavier/Glorot** uses $\sigma = \sqrt{\frac{2}{n_{\text{in}} + n_{\text{out}}}}$ to balance forward and backward variance for $\tanh$; **He initialization** uses $\sigma = \sqrt{\frac{2}{n_{\text{in}}}}$ for ReLU because ReLU zeroes out the negative half, cutting variance in half.)*

---

## 7. How Neural Networks Learn: Two Fundamental Methods

A network with random weights drives randomly. Learning searches for parameters $\theta = (W_1, \mathbf{b}_1, W_2, \mathbf{b}_2)$ that maximize driving performance. You will build **both** major paradigms in this project!

---

### Method A: Neuroevolution (Zero-Order / Black-Box Optimization)

Used in **Prototypes 10 & 11**. Treat the whole weight bundle $\theta$ as a point in a high-dimensional space and measure each car's scalar **fitness** $F(\theta)$ (forward distance before crashing).

#### 1. Selection & Elitism — Why It Works
- Running $N$ cars in parallel samples $N$ different points in weight space simultaneously.
- **Elitism** copies the top $k$ brains untouched into the next generation.
  - **Why:** In high dimensions, most random mutations make a good driver *worse*. Preserving elites guarantees monotonic non-regression on a fixed track ($F_{\text{best}}^{(t+1)} \ge F_{\text{best}}^{(t)}$), acting as a ratchet that never loses a breakthrough.

#### 2. Gaussian Mutation — Why It Works
Each child perturbs a fraction of weights (`mutation_rate`) by adding zero-mean Gaussian noise:

$$w' = w + \epsilon, \qquad \epsilon \sim \mathcal{N}(0, \sigma^2)$$

- Most draws from a bell curve are **small** → fine-tunes steering and braking without breaking working behavior.
- Occasional tail draws are **larger** → escapes local optima (e.g., learning to brake before hairpins instead of crawling everywhere).
- Because $\mathbb{E}[\epsilon] = 0$, mutation explores symmetrically in all directions; selection chooses which direction survives.

#### 3. Row/Neuron-Wise Crossover — Why Random Element-Wise Mixing Breaks!

Why can't we just average two good parents $\frac{1}{2}(W_A + W_B)$ or randomly flip a coin for every single weight `W1[j, i]`?

**The Competing Conventions (Permutation Symmetry) Problem:**
Hidden neurons have no fixed meaning!
- Parent A might evolve Hidden Neuron **#2** to detect *"tight right turn ahead"* and wire it to steer right.
- Parent B might evolve that same detector in Hidden Neuron **#7**, while its Neuron #2 detects *"left wall close"*.

Randomly mixing individual entries inside Row #2 blends half a "right turn" detector with half a "left wall" detector — scrambling both!

**Why neuron-wise (row-wise) crossover works:**
In our explicit column-vector layout, Hidden Neuron `j` is one intact functional unit:
- Its 8 incoming weights: **row `j` of $W_1$** (`W1[j, :]`)
- Its bias: **row `j` of $\mathbf{b}_1$** (`b1[j, 0]`)
- Its 2 outgoing weights: **column `j` of $W_2$** (`W2[:, j]`)

Copying whole neuron units from Parent A or Parent B preserves working feature detectors intact rather than shredding them!

#### 4. Why Neuroevolution Shines in Games & RL
- Requires **zero differentiability** — crashing into a wall (`alive = False`) is a discontinuous cliff calculus cannot differentiate through, yet evolution handles it naturally.
- Automatically handles delayed credit assignment across the entire episode.

---

### Method B: Gradient Descent & Backpropagation (First-Order Optimization)

Used across modern deep learning (and inside Policy Gradients / Q-Networks in **Prototype 12**).

Suppose we have a differentiable **loss function** $L(\theta)$ measuring error (lower = better), such as Mean Squared Error between output $\mathbf{y}$ and target $\hat{\mathbf{y}}$:

$$L = \frac{1}{2} \sum_{k} (y_k - \hat{y}_k)^2$$

*(The $\frac{1}{2}$ cancels the `2` when differentiating the square.)*

#### 1. Why Gradient Descent Moves Downhill (Proof via Taylor Expansion)

For any small step $\Delta \theta$, the first-order Taylor approximation is:

$$L(\theta + \Delta \theta) \approx L(\theta) + \nabla_\theta L(\theta) \cdot \Delta \theta$$

By the dot-product angle formula:

$$\nabla_\theta L \cdot \Delta \theta = \|\nabla_\theta L\|\,\|\Delta \theta\|\,\cos\phi$$

To make the change in loss as **negative** as possible for a given step size $\|\Delta \theta\|$, we minimize $\cos\phi$ by setting $\cos\phi = -1$ ($\phi = 180^\circ$) — pointing **directly opposite** to the gradient:

$$\theta_{\text{new}} = \theta - \eta \, \nabla_\theta L(\theta)$$

where $\eta > 0$ is the **learning rate** (small enough that the linear approximation holds, large enough to make steady progress).

#### 2. Why Backpropagation Works (Chain Rule + Reverse-Mode Reuse)

**Naive way (Finite Differences):** Nudge one weight by $\varepsilon = 10^{-5}$, re-run the whole network, measure $\frac{L(w + \varepsilon) - L(w)}{\varepsilon}$. For $P$ weights, that requires **$P$ separate forward passes** — completely infeasible for large networks.

**Backpropagation:** Computes **all $P$ partial derivatives in ONE backward pass** by saving the forward-pass values and sending an error sensitivity vector $\boldsymbol{\delta}$ backward from output to input.

Here is the exact derivation for our `8 → 10 → 2` network with **explicit 2D column-vector shapes** (check every inner dimension!):

**Forward pass (save $\mathbf{x}, \mathbf{h}, \mathbf{y}$):**
1. $\mathbf{z}_1 = W_1 \mathbf{x} + \mathbf{b}_1$ — shape `(10, 8) @ (8, 1) = (10, 1)`
2. $\mathbf{h} = \tanh(\mathbf{z}_1)$ — shape `(10, 1)`
3. $\mathbf{z}_2 = W_2 \mathbf{h} + \mathbf{b}_2$ — shape `(2, 10) @ (10, 1) = (2, 1)`
4. $\mathbf{y} = \tanh(\mathbf{z}_2)$ — shape `(2, 1)`

**Step 1 — Output layer sensitivity ($\boldsymbol{\delta}_2 = \frac{\partial L}{\partial \mathbf{z}_2}$, shape `(2, 1)`):**

By the chain rule through $\mathbf{y} = \tanh(\mathbf{z}_2)$ (using $\frac{d}{dz}\tanh(z) = 1 - \tanh^2(z) = 1 - y^2$):

$$\boldsymbol{\delta}_2 = \frac{\partial L}{\partial \mathbf{y}} \odot (1 - \mathbf{y}^2) = (\mathbf{y} - \hat{\mathbf{y}}) \odot (1 - \mathbf{y}^2) \qquad \text{shape } (2, 1)$$

*(Here $\odot$ is element-wise multiplication `*`.)*

**Step 2 — Gradients for $W_2$ and $\mathbf{b}_2$:**

Since $z_{2,k} = \sum_j W_2[k, j]\,h_j + b_{2,k}$, we have $\frac{\partial z_{2,k}}{\partial W_2[k, j]} = h_j$ and $\frac{\partial z_{2,k}}{\partial b_{2,k}} = 1$:

$$\frac{\partial L}{\partial W_2} = \boldsymbol{\delta}_2 \mathbf{h}^\top \qquad \text{shape } (2, 1) \;@\; (1, 10) = (2, 10)$$

$$\frac{\partial L}{\partial \mathbf{b}_2} = \boldsymbol{\delta}_2 \qquad \text{shape } (2, 1)$$

Notice how the outer product `(2, 1) @ (1, 10)` automatically builds a `(2, 10)` matrix whose `(k, j)` entry is $\delta_{2,k} h_j$ — matching $W_2$'s exact shape!

**Step 3 — Why $W_2^\top$ Appears When Sending Blame Backward to Hidden Layer:**

In the forward pass, hidden neuron $j$ (`h[j, 0]`) feeds into **both** outputs $k \in \{0, 1\}$ via column $j$ of $W_2$ (`W2[k, j]`). By the multivariable chain rule, we sum its blame across all outputs $k$:

$$\frac{\partial L}{\partial h_j} = \sum_{k} \frac{\partial L}{\partial z_{2,k}} \frac{\partial z_{2,k}}{\partial h_j} = \sum_{k} W_2[k, j] \, \delta_{2,k}$$

That sum is the dot product of **column $j$ of $W_2$** (= **row $j$ of $W_2^\top$**) with $\boldsymbol{\delta}_2$! Across all 10 hidden neurons at once:

$$\frac{\partial L}{\partial \mathbf{h}} = W_2^\top \boldsymbol{\delta}_2 \qquad \text{shape } (10, 2) \;@\; (2, 1) = (10, 1)$$

Intuitively: **the forward pass pushes signals forward through $W_2$; the backward pass pulls blame backward through the exact same wires in reverse ($W_2^\top$).**

**Step 4 — Hidden layer sensitivity ($\boldsymbol{\delta}_1$) and gradients for $W_1, \mathbf{b}_1$:**

Pass the blame through the hidden layer's $\tanh$ derivative:

$$\boldsymbol{\delta}_1 = (W_2^\top \boldsymbol{\delta}_2) \odot (1 - \mathbf{h}^2) \qquad \text{shape } (10, 1)$$

Then apply the same outer-product rule as Step 2:

$$\frac{\partial L}{\partial W_1} = \boldsymbol{\delta}_1 \mathbf{x}^\top \qquad \text{shape } (10, 1) \;@\; (1, 8) = (10, 8)$$

$$\frac{\partial L}{\partial \mathbf{b}_1} = \boldsymbol{\delta}_1 \qquad \text{shape } (10, 1)$$

**Why this is fast:** Because $\boldsymbol{\delta}_2$ is computed **once** and reused for every weight in $W_2$ and every neuron in Layer 1, the entire backward pass costs only ~2× a single forward pass — whether you have 100 weights or 100 million!

#### 3. Why Saturation Causes "Vanishing Gradients"
In Step 4, $\boldsymbol{\delta}_1$ multiplies by $(1 - \mathbf{h}^2)$. If a hidden neuron is saturated ($h_j \approx \pm 1$), then $1 - h_j^2 \approx 0$ — wiping out the blame flowing back to $W_1$ so the neuron stops learning. That is why input normalization (Section 5) and $\sqrt{1/n_{\text{in}}}$ initialization (Section 6) matter so much.

---

## 8. Bridging to Reinforcement Learning (Why Racing Needs More Than Standard Backprop)

In **Supervised Learning**, a dataset tells you the exact target $\hat{\mathbf{y}}$ at every step, so you can compute $(\mathbf{y} - \hat{\mathbf{y}})$ directly.

In **Racing (Reinforcement Learning)**, nobody gives you a labeled table of *"exact optimal steering at frame 42."* You only observe **rewards** (forward progress) and **failure** (crashing seconds later).

The three RL families bridge that gap in different ways:

1. **Neuroevolution (Prototypes 10–11):** Skip derivatives; evaluate whole-episode fitness, keep elites, mutate, and breed.
2. **Policy Gradients / REINFORCE (Prototype 12 candidate):** Output a **probability distribution** over actions (e.g., via Softmax), sample actions, play an episode, then use backprop to **raise the log-probability** of actions from high-reward runs and lower it for bad runs:
   $$\Delta \theta \propto R \cdot \nabla_\theta \log \pi_\theta(a \mid s)$$
   *(Why $\log \pi$ works: $\nabla \log \pi = \frac{\nabla \pi}{\pi}$, which mathematically turns an expectation over sampled actions into a gradient without differentiating through the physics engine!)*
3. **Q-Learning / Value-Based RL (Prototype 12 candidate):** Estimate a **Q-value** $Q(s, a)$ = *"expected total future reward if I take action $a$ in state $s$ and drive well afterward,"* updated via the **Bellman equation**:
   $$Q(s, a) \leftarrow Q(s, a) + \alpha \Big[\underbrace{r + \gamma \max_{a'} Q(s', a')}_{\text{1-step lookahead target}} - Q(s, a)\Big]$$
   *(Why this works: bootstrapping combines the real immediate reward $r$ with the best estimated future value from the next state $s'$, gradually propagating crash penalties backward to the curve entry that caused them.)*

---

## 9. Quick Reference Cheat Sheet (`8 → 10 → 2` Racer Brain, Explicit 2D Column Vectors)

| Component | Shape | NumPy Expression | Why It Works |
| :--- | :--- | :--- | :--- |
| Input vector `x` | `(8, 1)` | `np.array([*rays, speed / MAX_SPEED]).reshape(8, 1)` | Equal `[0, 1]` scale stops speed from drowning out rays; explicit 2D column vector. |
| Layer 1 weights `w1` | `(10, 8)` | `np.random.randn(10, 8) * np.sqrt(1 / 8)` | Each row is 1 hidden neuron's 8 wire weights; keeps $\text{Var}(z_1) \approx 1$. |
| Layer 1 biases `b1` | `(10, 1)` | `np.zeros((10, 1))` | Lets each neuron's decision boundary shift off the origin. |
| Hidden layer `h` | `(10, 1)` | `np.tanh(w1 @ x + b1)` | `(10, 8) @ (8, 1) → (10, 1)` = all 10 dot products at once; $\tanh$ prevents linear collapse. |
| Layer 2 weights `w2` | `(2, 10)` | `np.random.randn(2, 10) * np.sqrt(1 / 10)` | Each row maps the 10 hidden features to `throttle` / `steering`; keeps $\text{Var}(z_2) \approx 1$. |
| Layer 2 biases `b2` | `(2, 1)` | `np.zeros((2, 1))` | Sets default throttle/steering offset. |
| Output `y` | `(2, 1)` | `np.tanh(w2 @ h + b2)` | `(2, 10) @ (10, 1) → (2, 1)` in `(-1, 1)` matching `Car.update(throttle, steering)`. |
| Extract controls | scalars | `float(y[0, 0]), float(y[1, 0])` | Clean Python floats for `(throttle, steering)`. |
